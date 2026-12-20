"""M12 Collection and delivery: shipments, cargo, handoffs, proofs."""
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional, Sequence
import uuid

from fastapi import APIRouter, Response
from pydantic import Field
from sqlalchemy import or_, select

from app.api.v1.orders import order_scope
from app.core import clock
from app.core.act import Act, allow, invalid, mandate_invalid, unavailable
from app.core.exceptions import AppException, conflict
from app.models.auth import Role, User
from app.models.contract import Schedule
from app.models.farming import Location, Season
from app.models.fulfilment import SHIPMENT_TRANSITIONS, Cargo, Handoff, Proof, Shipment
from app.models.harvest import Lot
from app.models.kf_base import ZERO
from app.models.trade import Order
from app.schemas.common import ok
from app.services import agreement_service, alerts, finance_service, stock
from app.services import fulfilment_service as ffs
from app.services.common import assert_transition, get_system_settings
from app.services.export_service import render_document_pdf
from app.services.resource import Body, Edit, Qty, Resource, add_labels, jsonable, next_doc_no, patch, serialize, utc

router = APIRouter()
Fee = Field(default=None, ge=0, max_digits=18, decimal_places=4)
Place = Field(default=None, min_length=2, max_length=200)


def shipment_scope(a: Act):
    """Trade parties and the assigned driver (SEC-04)."""
    if a.is_staff:
        return None
    mine = Shipment.carrier_id == a.cu.id
    return mine if a.org_id is None else or_(mine, Shipment.order_id.in_(select(Order.id).where(order_scope(a))))


def shipment_ids(a: Act):
    w = shipment_scope(a)
    return select(Shipment.id) if w is None else select(Shipment.id).where(w)


# ================================================================ shipments
async def directions(a: Act, s: Shipment, lots: Sequence[uuid.UUID]) -> Optional[dict[str, Any]]:
    """SEC-04 / SEC-05: the person who collects sees the consented farm point, only until the load has left."""
    farm = select(Season.farm_id).join(Lot, Lot.season_id == Season.id).where(Lot.id.in_(lots))
    loc = (await a.db.execute(select(Location).where(Location.farm_id.in_(farm), Location.verified_at.is_not(None)).limit(1))).scalars().first()
    if loc is None or not loc.consent_ref:
        return None
    return jsonable({"latitude": loc.latitude, "longitude": loc.longitude, "instructions": loc.instructions})


async def shipment_view(a: Act, rows: Sequence[Shipment]) -> list[dict[str, Any]]:
    trades = {o.id: o for o in (await a.db.execute(select(Order).where(Order.id.in_([s.order_id for s in rows])))).scalars().all()} if rows else {}
    out = []
    for s in rows:
        o, load = trades[s.order_id], await ffs.manifest(a.db, s.id)
        buyer = a.org_id is not None and a.org_id == o.buyer_id
        d = {**serialize(s, ("operation_key",)), "buyer_id": str(o.buyer_id), "seller_id": str(o.seller_id), "quantity": jsonable(sum((c.quantity for c in load), ZERO)), "holder": await ffs.holder(a.db, s, o.seller_id),
             "my_side": "BUYER" if buyer else "SELLER" if o.seller_id == a.org_id else "CARRIER" if s.carrier_id == a.cu.id else None, "is_carrier": s.carrier_id == a.cu.id, "fee_approved": s.fee == 0 or s.fee_approved_by is not None}
        if buyer and s.status in ("PLANNED", "DISPATCHED", "FAILED"):
            d["release_code"] = ffs.release_code(s)
        if len(rows) == 1 and s.status == "PLANNED" and (s.carrier_id == a.cu.id or (buyer and s.mode == "PICKUP")):
            d["farm_point"] = await directions(a, s, [c.lot_id for c in load])
        out.append(d)
    return await add_labels(a.db, out)


shipments = Resource(router, "/shipments", Shipment, "logistics", ("API-LOG-001", "API-LOG-003", "API-LOG-007"), shipment_scope, shipment_view,
                     search=(Shipment.doc_no, Shipment.origin_ref, Shipment.destination_ref), filters=("status", "order_id", "schedule_id", "mode", "carrier_id"), sort=("collect_from", "doc_no", "dispatched_at"))


class Plan(Body):
    mode: Optional[str] = Field(default=None, pattern="^(PICKUP|FARMER|CARRIER)$")
    schedule_id: Optional[uuid.UUID] = None
    origin_ref: Optional[str] = Place
    destination_ref: Optional[str] = Place
    carrier_id: Optional[uuid.UUID] = None
    fee: Optional[Decimal] = Fee
    collect_from: Optional[datetime] = None
    collect_to: Optional[datetime] = None


class ShipmentNew(Plan):
    order_id: uuid.UUID
    mode: str = Field(pattern="^(PICKUP|FARMER|CARRIER)$")


class ShipmentEdit(Plan, Edit):
    pass


class PlanAction(Plan):
    approve_fee: bool = False


class Dispatch(Body):
    release_code: Optional[str] = Field(default=None, max_length=20)
    note: Optional[str] = Field(default=None, max_length=500)


async def _check_plan(a: Act, s: Shipment, o: Order) -> None:
    if s.mode == "PICKUP" and s.fee != 0:
        raise invalid("PICKUP_HAS_NO_FEE", "Buyer pickup has no freight", "ការមកយកដោយអ្នកទិញមិនមានថ្លៃដឹកជញ្ជូនទេ")
    if (s.collect_from is None) != (s.collect_to is None) or (s.collect_from and s.collect_to and s.collect_to <= s.collect_from):
        raise invalid("INVALID_WINDOW", "The window must end after it starts", "រយៈពេលត្រូវបញ្ចប់ក្រោយពេលចាប់ផ្តើម")
    if s.carrier_id:
        u = (await a.db.execute(select(User).where(User.id == s.carrier_id, User.is_active.is_(True)))).scalar_one_or_none()
        driver = u is not None and (await a.db.execute(select(Role.code).where(Role.id == u.role_id))).scalar() == "DELIVERY_DRIVER"
        if u is None or not (driver or u.id in await alerts.members(a.db, o.seller_id, o.buyer_id)):
            raise invalid("INVALID_CARRIER", "Choose a registered driver", "សូមជ្រើសរើសអ្នកបើកបរដែលបានចុះឈ្មោះ")
    if s.schedule_id:
        plan = await a.find(Schedule, s.schedule_id)
        g = await agreement_service.live_agreement(a.db, o.id, "ACTIVE")
        if g is None or plan.agreement_id != g.id or plan.state != "SCHEDULED":
            raise invalid("INVALID_SCHEDULE", "Choose a confirmed installment of this order", "សូមជ្រើសរើសការដឹកជញ្ជូនដែលបានបញ្ជាក់នៃការបញ្ជាទិញនេះ")


async def _create(a: Act, order_id: uuid.UUID, body: Plan) -> Shipment:
    o = await a.lock(Order, order_id)
    if not a.is_staff:
        a.party(o.buyer_id, o.seller_id)
    if o.status not in ("CONFIRMED", "ALLOCATED"):
        raise conflict("INVALID_STATE", "Only a confirmed order can be shipped", "អាចដឹកជញ្ជូនបានតែការបញ្ជាទិញដែលបានបញ្ជាក់", {"current": o.status})
    plan = await a.find(Schedule, body.schedule_id) if body.schedule_id else None
    line = (await agreement_service.current_lines(a.db, o.id))[0].snapshot
    mode = body.mode or "PICKUP"
    s = Shipment(doc_no=await next_doc_no(a.db, "SHP"), status="PLANNED", order_id=o.id, schedule_id=body.schedule_id, mode=mode, origin_ref=body.origin_ref or f"{line['farm']}, {line.get('public_area') or '-'}",
                 destination_ref=body.destination_ref or (plan.destination if plan else await ffs.org_name(a.db, o.buyer_id)), carrier_id=body.carrier_id, fee=body.fee or ZERO, currency=o.currency,
                 collect_from=utc(body.collect_from) if body.collect_from else plan.window_start if plan else None, collect_to=utc(body.collect_to) if body.collect_to else plan.window_end if plan else None, operation_key=f"{a.cu.id}:{a.operation_key}"[:120], created_by=a.cu.id)
    if a.org_id == o.seller_id and mode == "FARMER" and s.carrier_id is None:
        s.carrier_id = a.cu.id
    if a.org_id == o.buyer_id and s.fee > 0:
        s.fee_approved_by = a.cu.id
    await _check_plan(a, s, o)
    a.db.add(s)
    await a.db.flush()
    await alerts.queue(a.db, await alerts.members(a.db, o.buyer_id, o.seller_id), kind="SHIPMENT", title=f"{s.doc_no} planned for {o.doc_no}", message=f"Freight {jsonable(s.fee)} {s.currency}. The buyer must approve it." if s.fee and not s.fee_approved_by else "", href=f"/log/shipments?open={s.id}", entity=s)
    return s


@router.post("/shipments", status_code=201, tags=["shipments"])
async def create_shipment(body: ShipmentNew, a: Act = allow("logistics", "create")):
    """API-LOG-002 / FR-096"""
    s = await _create(a, body.order_id, body)
    return await shipments.done(a, s, "CREATE", mode=s.mode, fee=s.fee)


def _apply_plan(a: Act, s: Shipment, o: Order, changes: dict[str, Any]) -> None:
    old_fee = s.fee
    for k, v in changes.items():
        if v is not None:
            setattr(s, k, utc(v) if isinstance(v, datetime) else v)
    if s.mode == "PICKUP" and "fee" not in changes:
        s.fee = ZERO
    if s.fee != old_fee:
        s.fee_approved_by = a.cu.id if a.org_id == o.buyer_id and s.fee > 0 else None


@router.patch("/shipments/{id}", tags=["shipments"])
async def edit_shipment(id: uuid.UUID, body: ShipmentEdit, a: Act = allow("logistics", "update")):
    """API-LOG-004: planned shipments only."""
    s = await shipments.visible(a, id)
    o = await a.lock(Order, s.order_id)
    s = await shipments.lock(a, id)
    if s.status != "PLANNED":
        raise conflict("INVALID_STATE", "Only a planned shipment can be edited", "អាចកែបានតែការដឹកជញ្ជូនដែលបានគ្រោងទុក")
    patch(s, Edit(row_version=body.row_version))
    _apply_plan(a, s, o, body.model_dump(exclude_unset=True, exclude={"row_version"}))
    await _check_plan(a, s, o)
    return await shipments.done(a, s, "UPDATE", mode=s.mode, fee=s.fee)


@router.post("/shipments/{id}/plan", tags=["shipments"])
async def plan_shipment(id: uuid.UUID, body: PlanAction, a: Act = allow("logistics", "manage")):
    """API-LOG-005 / FR-096: {id} is a shipment, or an order whose party arranges its own transport. Also the buyer's freight approval."""
    s = (await a.db.execute(select(Shipment).where(Shipment.id.in_(shipment_ids(a)), Shipment.id == id))).scalar_one_or_none()
    changes = body.model_dump(exclude_unset=True, exclude={"approve_fee"})
    if s is None:
        if (await a.db.execute(select(Order.id).where(Order.id == id, *([] if a.is_staff else [order_scope(a)])))).first() is None:
            raise unavailable()
        s = await _create(a, id, body)
        return await shipments.done(a, s, "PLAN", mode=s.mode, fee=s.fee)
    o = await a.lock(Order, s.order_id)
    s = await shipments.lock(a, id)
    if not a.is_staff and a.org_id not in (o.buyer_id, o.seller_id):
        raise mandate_invalid("The trade parties or a dispatcher plan the shipment")
    if s.status != "PLANNED":
        raise conflict("INVALID_STATE", "The shipment has already left", "ការដឹកជញ្ជូនបានចាកចេញហើយ", {"current": s.status})
    _apply_plan(a, s, o, changes)
    if body.approve_fee:
        a.party(o.buyer_id, message="Only the buyer approves the freight")
        s.fee_approved_by = a.cu.id
    await _check_plan(a, s, o)
    return await shipments.done(a, s, "PLAN", mode=s.mode, fee=s.fee, fee_approved=s.fee_approved_by is not None)


def _operator(a: Act, s: Shipment, o: Order) -> None:
    """Dispatcher, assigned driver, or the party that moves the goods."""
    if a.cu.role_code in ("DISPATCHER", "SUPER_ADMIN") or s.carrier_id == a.cu.id:
        return
    if a.org_id is None or a.org_id not in (o.seller_id, *([o.buyer_id] if s.mode == "PICKUP" else [])):
        raise mandate_invalid("Only the dispatcher, the driver or the moving party may do this")


@router.post("/shipments/{id}/dispatch", tags=["shipments"])
async def dispatch_shipment(id: uuid.UUID, body: Dispatch, a: Act = allow("logistics", "manage")):
    """API-LOG-006 / FR-097: allocated lots, confirmed window, approved freight. Replays never move stock twice."""
    s = await shipments.visible(a, id)
    o = await a.lock(Order, s.order_id)
    s = await shipments.lock(a, id)
    _operator(a, s, o)
    assert_transition(SHIPMENT_TRANSITIONS, s.status, "DISPATCHED", "Shipment")
    load = await ffs.manifest(a.db, s.id)
    if not load:
        raise conflict("CARGO_REQUIRED", "Scan the allocated lots first", "សូមស្កេនឡូតិ៍ដែលបានបែងចែកជាមុន")
    first = s.status == "PLANNED"
    if first:
        if s.collect_from is None or s.collect_to is None:
            raise conflict("WINDOW_REQUIRED", "Confirm the collection window first", "សូមបញ្ជាក់រយៈពេលប្រមូលជាមុន")
        if not s.collect_from <= clock.now() <= s.collect_to:
            raise conflict("OUTSIDE_WINDOW", "Now is outside the confirmed collection window", "ពេលនេះនៅក្រៅរយៈពេលប្រមូលដែលបានបញ្ជាក់", jsonable({"from": s.collect_from, "to": s.collect_to}))
        for c in load:
            if await ffs.assigned_quantity(a.db, o.id, c.lot_id) < await ffs.loaded_quantity(a.db, o.id, c.lot_id):
                raise conflict("LOT_NOT_ALLOCATED", "The load is no longer covered by the allocation", "ទំនិញមិនត្រូវបានគ្របដណ្តប់ដោយការបែងចែកទៀតទេ")
    if s.fee > 0 and s.fee_approved_by is None:
        raise conflict("APPROVAL_REQUIRED", "The buyer must approve the freight first", "អ្នកទិញត្រូវអនុម័តថ្លៃដឹកជញ្ជូនជាមុន")
    if s.mode != "PICKUP" and s.carrier_id is None:
        raise conflict("CARRIER_REQUIRED", "Assign a driver first", "សូមចាត់តាំងអ្នកបើកបរជាមុន")
    if s.mode == "PICKUP" and first and a.org_id != o.buyer_id and not ffs.code_matches(s, body.release_code):
        raise AppException(403, "RECIPIENT_UNVERIFIED", "Ask the collector for the buyer's release code. The shipment number alone is not enough.", "សូមសុំលេខកូដបញ្ចេញរបស់អ្នកទិញ។ លេខដឹកជញ្ជូនតែមួយមុខមិនគ្រប់គ្រាន់ទេ។")
    s.attempt += 1
    if first:
        for c in load:
            lot = await ffs.lot_row(a, c.lot_id)
            await stock.transfer(a.db, lot, c.quantity, "DISPATCH", stock.FARM, stock.TRANSIT, s.origin_ref, s.doc_no, f"dispatch:{s.id}:{c.lot_id}", a.cu.id)
        if s.mode == "PICKUP":
            await ffs.hand_over(a, s, o, "LOADING", await ffs.org_name(a.db, o.buyer_id), org=o.buyer_id, confirmed=True, key=f"load:{s.id}")
        else:
            await ffs.hand_over(a, s, o, "LOADING", await ffs.user_name(a.db, s.carrier_id), user=s.carrier_id, confirmed=True, key=f"load:{s.id}")
    s.status, s.dispatched_at = "DISPATCHED", clock.now()
    await a.db.flush()
    await alerts.queue(a.db, await alerts.members(a.db, o.buyer_id, o.seller_id), kind="SHIPMENT", title=f"{s.doc_no} left for {s.destination_ref}", message=f"Attempt {s.attempt}", href=f"/log/shipments?open={s.id}", entity=s, key=f"left:{s.id}:{s.attempt}")
    return await shipments.done(a, s, "DISPATCH", reason=body.note, attempt=s.attempt)


@router.get("/shipments/{id}/receipt", tags=["shipments"])
async def delivery_receipt(id: uuid.UUID, a: Act = allow("logistics", "view")):
    """Appendix K delivery receipt (PDF)."""
    s = await shipments.visible(a, id)
    d, o, cfg = await shipments.one(a, s), await a.find(Order, s.order_id), await get_system_settings(a.db)
    graded: dict[uuid.UUID, tuple[Decimal, Decimal]] = {}
    for i, x in await finance_service.final_decisions(a.db, o.id):
        got = graded.get(i.lot_id, (ZERO, ZERO))
        graded[i.lot_id] = (got[0] + x.accepted, got[1] + x.rejected)
    load = await ffs.manifest(a.db, s.id)
    codes = dict((await a.db.execute(select(Lot.id, Lot.lot_code).where(Lot.id.in_([c.lot_id for c in load])))).all())
    proofs = (await a.db.execute(select(Proof).where(Proof.shipment_id == s.id).order_by(Proof.captured_at))).scalars().all()
    local = lambda t: t.astimezone(clock.LOCAL_TZ).strftime("%d %b %Y %H:%M") if t else "-"  # noqa: E731
    pdf = render_document_pdf(
        title="DELIVERY RECEIPT", subtitle=f"{s.doc_no} · {s.status}", org_name=cfg.org_name_en, org_info=cfg.address,
        meta_lines=[("Order", d["order_label"]), ("Seller", d["seller_label"]), ("Buyer", d["buyer_label"]), ("From", s.origin_ref), ("To", s.destination_ref), ("Left", local(s.dispatched_at)), ("Received", local(s.delivered_at)), ("Custody", d["holder"]),
                    *[(f"Proof, attempt {p.attempt}", f"{p.result}, {p.recipient_ref}, {local(p.captured_at)}{', verified' if p.verified_at else ''}{': ' + p.reason if p.reason else ''}") for p in proofs]],
        headers=["Lot", "Packages", "Seal", "Delivered (kg)", "Accepted (kg)", "Returned (kg)"],
        rows=[[codes[c.lot_id], str(c.package_count), c.seal_ref or "-", jsonable(c.quantity), *[jsonable(q) for q in graded.get(c.lot_id, ("-", "-"))]] for c in load], totals=[("Delivered (kg)", d["quantity"])],
        footer_note="A signed arrival confirms receipt only. Quality is accepted in the inspection decision.")
    return Response(bytes(pdf), media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{s.doc_no}.pdf"', "Cache-Control": "private, no-store"})


# ================================================================ cargo
cargo = Resource(router, "/cargo", Cargo, "logistics", ("API-LOG-008", "API-LOG-009", "API-LOG-012"), lambda a: None if a.is_staff else Cargo.shipment_id.in_(shipment_ids(a)),
                 search=(Cargo.seal_ref,), filters=("shipment_id", "lot_id"), sort=("quantity",))


class Scan(Body):
    shipment_id: uuid.UUID
    lot: str = Field(min_length=3, max_length=60, description="Lot id, lot code or QR reference")
    quantity: Optional[Qty] = None
    package_count: int = Field(default=1, ge=1, le=100000)
    seal_ref: Optional[str] = Field(default=None, max_length=120)


class Why(Body):
    reason: str = Field(min_length=3, max_length=500)


async def _planned(a: Act, shipment_id: uuid.UUID) -> tuple[Shipment, Order]:
    s = await shipments.visible(a, shipment_id)
    o = await a.lock(Order, s.order_id)
    s = await shipments.lock(a, shipment_id)
    _operator(a, s, o)
    if s.status != "PLANNED":
        raise conflict("INVALID_STATE", "The manifest is closed", "បញ្ជីទំនិញបានបិទហើយ", {"current": s.status})
    return s, o


@router.post("/cargo/scan", tags=["cargo"])
async def scan_cargo(body: Scan, a: Act = allow("logistics", "manage")):
    """API-LOG-011 / FR-098 / FR-099: only lots assigned to this order, and never twice."""
    s, o = await _planned(a, body.shipment_id)
    code = body.lot.removeprefix("KF:")
    try:
        match = Lot.id == uuid.UUID(code)
    except ValueError:
        match = Lot.lot_code == code.upper()
    lot = (await a.db.execute(select(Lot).where(match))).scalar_one_or_none()
    assigned = await ffs.assigned_quantity(a.db, o.id, lot.id) if lot else ZERO
    if lot is None or assigned <= 0:
        raise conflict("LOT_NOT_ALLOCATED", "This lot is not allocated to the order", "ឡូតិ៍នេះមិនត្រូវបានបែងចែកសម្រាប់ការបញ្ជាទិញនេះទេ")
    row = (await a.db.execute(select(Cargo).where(Cargo.shipment_id == s.id, Cargo.lot_id == lot.id, Cargo.removed_at.is_(None)))).scalar_one_or_none()
    if row is not None:
        return await cargo.done(a, row, "SCAN_REPEAT", quantity=ZERO, extra={"added": "0"})
    left = assigned - await ffs.loaded_quantity(a.db, o.id, lot.id)
    qty = body.quantity or left
    if s.schedule_id and body.quantity is None:
        plan = await a.find(Schedule, s.schedule_id)
        qty = min(left, plan.qty - sum((c.quantity for c in await ffs.manifest(a.db, s.id)), ZERO))
    if qty <= 0 or qty > left:
        raise conflict("ALREADY_LOADED", f"Only {jsonable(left)} kg of this lot is left to load", f"នៅសល់តែ {jsonable(left)} គ.ក្រ ដើម្បីផ្ទុក", {"left": jsonable(left)})
    row = Cargo(shipment_id=s.id, lot_id=lot.id, quantity=qty, package_count=body.package_count, seal_ref=body.seal_ref, created_by=a.cu.id)
    a.db.add(row)
    return await cargo.done(a, row, "SCAN", quantity=qty, extra={"added": jsonable(qty)})


@router.post("/cargo/{id}/remove", tags=["cargo"])
async def remove_cargo(id: uuid.UUID, body: Why, a: Act = allow("logistics", "manage")):
    """API-LOG-010: before departure only."""
    c = await cargo.visible(a, id)
    await _planned(a, c.shipment_id)
    c = await cargo.lock(a, id)
    if c.removed_at:
        raise conflict("INVALID_STATE", "This load line is already removed", "ជួរទំនិញនេះបានដកចេញរួចហើយ")
    c.removed_at = clock.now()
    return await cargo.done(a, c, "REMOVE", reason=body.reason)


# ================================================================ handoffs
async def handoff_view(a: Act, rows: Sequence[Handoff]) -> list[dict[str, Any]]:
    return await add_labels(a.db, [{**serialize(h, ("event_key",)), "state": "CONFIRMED" if h.confirmed_at else "PENDING",
                                    "my_turn": h.confirmed_at is None and (h.next_user_id == a.cu.id or (h.next_org_id is not None and h.next_org_id == a.org_id))} for h in rows])


handoffs = Resource(router, "/handoffs", Handoff, "logistics", ("API-LOG-013", "API-LOG-014", ""), lambda a: None if a.is_staff else Handoff.shipment_id.in_(shipment_ids(a)), handoff_view,
                    search=(Handoff.previous_holder, Handoff.next_holder), filters=("shipment_id", "kind"), sort=("at_time",), default_sort="-at_time")


class HandoffNew(Body):
    shipment_id: uuid.UUID
    kind: str = Field(default="ARRIVAL", pattern="^(TRANSFER|ARRIVAL|RETURN)$")
    next_driver_id: Optional[uuid.UUID] = None


class Confirm(Body):
    note: Optional[str] = Field(default=None, max_length=500)


@router.post("/handoffs/record", tags=["handoffs"])
async def record_handoff(body: HandoffNew, a: Act = allow("logistics", "manage")):
    """API-LOG-016 / FR-100: names the next holder. Responsibility stays where it is until that holder confirms."""
    s = await shipments.visible(a, body.shipment_id)
    o = await a.lock(Order, s.order_id)
    s = await shipments.lock(a, s.id)
    _operator(a, s, o)
    if s.status not in ("DISPATCHED", "FAILED"):
        raise conflict("INVALID_STATE", "Custody changes only on the way", "ការប្រគល់អាចធ្វើបានតែពេលកំពុងដឹក", {"current": s.status})
    if await ffs.pending_handoff(a.db, s):
        raise conflict("HANDOFF_PENDING", "The last handoff still waits for confirmation", "ការប្រគល់ចុងក្រោយកំពុងរង់ចាំការបញ្ជាក់")
    key = f"handoff:{a.cu.id}:{a.operation_key}"
    if body.kind == "TRANSFER":
        u = (await a.db.execute(select(User).join(Role, Role.id == User.role_id).where(User.id == body.next_driver_id, Role.code == "DELIVERY_DRIVER", User.is_active.is_(True)))).scalar_one_or_none()
        if u is None or u.id == s.carrier_id:
            raise invalid("INVALID_CARRIER", "Choose another registered driver", "សូមជ្រើសរើសអ្នកបើកបរផ្សេង")
        h = await ffs.hand_over(a, s, o, "TRANSFER", u.full_name_en, user=u.id, confirmed=False, key=key)
    else:
        org = o.buyer_id if body.kind == "ARRIVAL" else o.seller_id
        h = await ffs.hand_over(a, s, o, body.kind, await ffs.org_name(a.db, org), org=org, confirmed=False, key=key)
        await alerts.queue(a.db, await alerts.members(a.db, org), kind="SHIPMENT", title=f"{s.doc_no}: confirm that you hold the goods", href=f"/log/handoffs?open={h.id}", entity=h)
    await a.db.commit()
    return ok(await handoffs.one(a, h))


@router.post("/handoffs/{id}/confirm", tags=["handoffs"])
async def confirm_handoff(id: uuid.UUID, body: Confirm, a: Act = allow("logistics", "manage")):
    """API-LOG-015 / FR-101: the next holder takes custody. It accepts no quality and does not complete delivery."""
    h = await handoffs.visible(a, id)
    s = await a.lock(Shipment, h.shipment_id)
    h = await handoffs.lock(a, id)
    if h.next_user_id != a.cu.id and (h.next_org_id is None or h.next_org_id != a.org_id):
        raise mandate_invalid("Only the named next holder may confirm", "មានតែអ្នកទទួលបន្ទាប់ដែលមានឈ្មោះប៉ុណ្ណោះអាចបញ្ជាក់បាន")
    if h.confirmed_at:
        raise conflict("INVALID_STATE", "This handoff is already confirmed", "ការប្រគល់នេះបានបញ្ជាក់រួចហើយ")
    h.confirmed_at, h.confirmed_by = clock.now(), a.cu.id
    if h.kind == "TRANSFER":
        s.carrier_id = h.next_user_id
    return await handoffs.done(a, h, "CONFIRM", reason=body.note)


# ================================================================ proofs
proofs = Resource(router, "/proofs", Proof, "logistics", ("API-LOG-017", "API-LOG-018", ""), lambda a: None if a.is_staff else Proof.shipment_id.in_(shipment_ids(a)),
                  lambda a, rows: _proof_view(a, rows), search=(Proof.recipient_ref, Proof.proof_ref), filters=("shipment_id", "result"), sort=("captured_at",), default_sort="-captured_at")


async def _proof_view(a: Act, rows: Sequence[Proof]) -> list[dict[str, Any]]:
    live = {i: (n, st) for i, n, st in (await a.db.execute(select(Shipment.id, Shipment.attempt, Shipment.status).where(Shipment.id.in_([p.shipment_id for p in rows])))).all()} if rows else {}
    return await add_labels(a.db, [{**serialize(p), "state": "VERIFIED" if p.verified_at else "UNVERIFIED" if p.result == "DELIVERED" else p.result,
                                    "can_verify": p.result == "DELIVERED" and p.verified_at is None and live[p.shipment_id] == (p.attempt, "DISPATCHED")} for p in rows])


class ProofNew(Body):
    shipment_id: uuid.UUID
    result: str = Field(pattern="^(DELIVERED|FAILED|RETURNED)$")
    recipient_ref: str = Field(min_length=2, max_length=200, description="Who received the goods, or who was absent")
    proof_ref: str = Field(min_length=3, max_length=255)
    reason: Optional[str] = Field(default=None, min_length=3, max_length=500)


class Verify(Body):
    release_code: Optional[str] = Field(default=None, max_length=20)


@router.post("/proofs/record", tags=["proofs"])
async def record_proof(body: ProofNew, a: Act = allow("logistics", "manage")):
    """API-LOG-020 / FR-102: arrival proof waits for verification. A failed attempt leaves the load pending redelivery."""
    s = await shipments.visible(a, body.shipment_id)
    o = await a.lock(Order, s.order_id)
    s = await shipments.lock(a, s.id)
    _operator(a, s, o)
    if body.result != "DELIVERED" and not body.reason:
        raise invalid("REASON_REQUIRED", "Explain why the goods were not delivered", "សូមពន្យល់ថាហេតុអ្វីទំនិញមិនត្រូវបានប្រគល់")
    if body.result == "DELIVERED" and s.status != "DISPATCHED":
        raise conflict("INVALID_STATE", "Dispatch the shipment first", "សូមបញ្ជូនទំនិញជាមុន", {"current": s.status})
    p = Proof(attempt=s.attempt, captured_at=clock.now(), actor_id=a.cu.id, created_by=a.cu.id, **body.model_dump())
    a.db.add(p)
    await a.db.flush()
    if body.result == "FAILED":
        assert_transition(SHIPMENT_TRANSITIONS, s.status, "FAILED", "Shipment")
        s.status = "FAILED"
        await a.audit("FAIL", s, reason=body.reason, attempt=s.attempt)
    elif body.result == "RETURNED":
        await ffs.give_back(a, s)
    if body.result != "DELIVERED":
        await alerts.queue(a.db, await alerts.members(a.db, o.buyer_id, o.seller_id), kind="SHIPMENT", title=f"{s.doc_no}: {'delivery failed' if body.result == 'FAILED' else 'returned to the farm'}", message=body.reason or "", href=f"/log/shipments?open={s.id}", entity=s)
    else:
        await alerts.queue(a.db, await alerts.members(a.db, o.buyer_id), kind="SHIPMENT", title=f"{s.doc_no}: confirm the arrival", message=f"Received by {body.recipient_ref}", href=f"/log/proofs?open={p.id}", entity=p)
    return await proofs.done(a, p, "RECORD", reason=body.reason, result=p.result)


@router.post("/proofs/{id}/verify", tags=["proofs"])
async def verify_proof(id: uuid.UUID, body: Verify, a: Act = allow("logistics", "manage")):
    """API-LOG-019 / FR-103: the buyer confirms in person, or the recipient shows the buyer's release code."""
    p = await proofs.visible(a, id)
    s = await shipments.visible(a, p.shipment_id)
    pools, o = await ffs.lock_trade(a, s.order_id)
    s = await shipments.lock(a, s.id)
    p = await proofs.lock(a, id)
    if p.verified_at:
        return ok(await proofs.one(a, p))
    if p.result != "DELIVERED" or s.status != "DISPATCHED" or p.attempt != s.attempt:
        raise conflict("INVALID_STATE", "This proof does not belong to the current attempt", "ភស្តុតាងនេះមិនមែនសម្រាប់ការដឹកជញ្ជូនបច្ចុប្បន្នទេ")
    if a.org_id is not None and a.org_id == o.buyer_id:
        how = "BUYER_MEMBER"
    elif ffs.code_matches(s, body.release_code):
        how = "RELEASE_CODE"
    else:
        raise AppException(403, "RECIPIENT_UNVERIFIED", "The recipient must show the buyer's release code. A reference number alone is not enough.", "អ្នកទទួលត្រូវបង្ហាញលេខកូដបញ្ចេញរបស់អ្នកទិញ។ លេខយោងតែមួយមុខមិនគ្រប់គ្រាន់ទេ។")
    p.verified_at, p.verified_by, p.verification = clock.now(), a.cu.id, how
    waiting = await ffs.pending_handoff(a.db, s)
    if waiting is not None and waiting.kind == "ARRIVAL":
        waiting.confirmed_at, waiting.confirmed_by = clock.now(), a.cu.id
        await a.audit("CONFIRM", waiting)
    elif await ffs.holder(a.db, s, o.seller_id) != (buyer := await ffs.org_name(a.db, o.buyer_id)):
        await ffs.hand_over(a, s, o, "ARRIVAL", buyer, org=o.buyer_id, confirmed=True, key=f"arrival:{p.id}")
    await ffs.deliver(a, s, o, pools)
    return await proofs.done(a, p, "VERIFY", verification=how, extra={"shipment_status": s.status, "order_status": o.status})


@router.get("/workspace/carriers", tags=["workspace"])
async def carriers(a: Act = allow("logistics", "view")):
    """Registered drivers for the assignment list: names only."""
    rows = (await a.db.execute(select(User.id, User.full_name_en, User.full_name_km).join(Role, Role.id == User.role_id).where(Role.code == "DELIVERY_DRIVER", User.is_active.is_(True)).order_by(User.full_name_en))).all()
    return ok([{"id": str(i), "name_en": en, "name_km": km} for i, en, km in rows])


__all__ = ["router"]
