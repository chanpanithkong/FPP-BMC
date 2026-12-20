"""M08 Advance reservations and orders."""
from decimal import Decimal
from typing import Any, Optional, Sequence
import uuid

from fastapi import APIRouter, Response
from pydantic import Field
from sqlalchemy import and_, or_, select, update

from app.api.v1.farming import Empty
from app.api.v1.market import listings
from app.core import clock
from app.core.act import Act, allow, invalid, unavailable
from app.core.exceptions import conflict
from app.models.farming import Farm, Mandate
from app.models.harvest import Lot, SupplyPool
from app.models.kf_base import ZERO
from app.models.market import Listing
from app.models.trade import ORDER_TRANSITIONS, RESERVATION_TRANSITIONS, Allocation, Order, OrderLine, Reservation
from app.schemas.common import ok
from app.services import agreement_service, alerts, capacity, order_service
from app.services.capacity import hold_expired, lock_pool, lot_free
from app.services.common import assert_transition, get_system_settings
from app.services.export_service import render_document_pdf
from app.services.resource import Body, Edit, Measured, Qty, Reason, Resource, add_labels, jsonable, patch, serialize

router = APIRouter()


def _farm_listings(a: Act):
    """Listings a cooperative sells for the caller's own farms: the owner follows those trades."""
    return select(Listing.id).join(Mandate, Mandate.id == Listing.mandate_id).join(Farm, Farm.id == Mandate.farm_id).where(Farm.organization_id == a.org_id)


# ================================================================ reservations
def reservation_scope(a: Act):
    return None if a.is_staff else or_(Reservation.buyer_id == a.org_id, Reservation.seller_id == a.org_id, Reservation.listing_id.in_(_farm_listings(a)))


async def reservation_view(a: Act, rows: Sequence[Reservation]) -> list[dict[str, Any]]:
    order_of = {r: (str(o), n) for r, o, n in (await a.db.execute(
        select(OrderLine.reservation_id, Order.id, Order.doc_no).join(Order, Order.id == OrderLine.order_id).where(OrderLine.reservation_id.in_([r.id for r in rows]), OrderLine.revision == 1))).all()} if rows else {}
    out = []
    for r in rows:
        d = serialize(r, () if r.buyer_id == a.org_id else ("operation_key",))
        if r.status == "HELD" and r.expires_at <= clock.now():
            d["status"] = "EXPIRED"  # expiry applies at once; the worker writes it within 60 s
        d["amount"] = jsonable(capacity.line_total(r.quantity, r.unit_price, r.currency))
        d["order_id"], d["order_no"] = order_of.get(r.id, (None, None))
        d["my_side"] = "BUYER" if r.buyer_id == a.org_id else "SELLER" if r.seller_id == a.org_id else None
        out.append(d)
    return await add_labels(a.db, out)


reservations = Resource(router, "/reservations", Reservation, "orders", ("API-RES-001", "API-RES-003", "API-RES-008"), reservation_scope, reservation_view,
                        search=(Reservation.doc_no,), filters=("status", "listing_id", "pool_id", "source_kind"), sort=("expires_at", "quantity", "doc_no"))


class ReservationNew(Measured):
    listing_id: uuid.UUID
    quantity: Qty


class ReservationEdit(Measured, Edit):
    quantity: Optional[Qty] = None


async def _hold(a: Act, listing: Listing, quantity: Decimal) -> Reservation:
    """FR-061 / FR-069"""
    mine = a.trader()
    r = await capacity.claim(a.db, listing=listing, buyer_id=mine, quantity=quantity, unit_price=listing.rate, operation_key=a.operation_key,
                             source_kind="LISTING", source_ref=str(listing.id), source_revision=listing.revision, actor=a.cu.id)
    await alerts.queue(a.db, await alerts.members(a.db, r.seller_id), kind="RESERVATION", title=f"New hold {r.doc_no}", message=f"{jsonable(quantity)} kg of {listing.headline}", href=f"/res/reservations?open={r.id}", entity=r, key=f"hold:{r.id}")
    return r


@router.post("/reservations", status_code=201, tags=["reservations"])
async def create_reservation(body: ReservationNew, a: Act = allow("orders", "create")):
    """API-RES-002 / FR-061: one atomic hold from the shared pool, or 409 CAPACITY_CHANGED."""
    r = await _hold(a, await listings.visible(a, body.listing_id), body.quantity)
    r.quoted = body.quoted
    return await reservations.done(a, r, "RESERVE", quantity=r.quantity)


@router.patch("/reservations/{id}", tags=["reservations"])
async def edit_reservation(id: uuid.UUID, body: ReservationEdit, a: Act = allow("orders", "update")):
    """API-RES-004: change the quantity of an active hold. The deadline does not move."""
    r = await reservations.visible(a, id)
    a.party(r.buyer_id)
    if body.quantity is None:
        raise invalid("VALUE_REQUIRED", "Enter a quantity", "សូមបញ្ចូលបរិមាណ")
    pool = await lock_pool(a.db, r.pool_id)
    r = await reservations.lock(a, id)
    if r.status == "EXPIRED":
        raise hold_expired()
    if r.status != "HELD" or r.source_kind != "LISTING":
        raise conflict("INVALID_STATE", "Only an unconfirmed checkout hold can change", "អាចកែបានតែការកក់ទុកដែលមិនទាន់បញ្ជាក់")
    listing = await a.find(Listing, r.listing_id)
    capacity.check_quantity(listing, body.quantity)
    delta = body.quantity - r.quantity
    if delta > 0:
        await capacity.check_sellable(a.db, listing, delta)
        free = await capacity.available_for(a.db, listing, pool)
        if free < delta:
            raise capacity.capacity_changed(pool, free)
    patch(r, body)
    pool.held += delta
    return await reservations.done(a, r, "UPDATE", quantity=r.quantity)


@router.post("/reservations/{id}/reserve", tags=["reservations"])
async def reserve_again(id: uuid.UUID, body: Empty, a: Act = allow("orders", "manage")):
    """API-RES-005 / FR-061: returns the live claim, or takes a fresh one after expiry or release at current terms."""
    r = await reservations.visible(a, id)
    a.party(r.buyer_id)
    if r.status in ("HELD", "CONFIRMED") and (r.status == "CONFIRMED" or r.expires_at > clock.now()):
        return ok(await reservations.one(a, r))
    if r.status == "CONVERTED":
        raise conflict("INVALID_STATE", "This hold already became an order", "ការកក់ទុកនេះបានក្លាយជាការបញ្ជាទិញហើយ")
    if r.source_kind != "LISTING":
        raise conflict("INVALID_STATE", "Negotiated terms need a new offer or bid", "ត្រូវដាក់ស្នើ ឬដេញថ្លៃថ្មី")
    fresh = await _hold(a, await listings.visible(a, r.listing_id), r.quantity)
    return await reservations.done(a, fresh, "RESERVE", quantity=fresh.quantity, replaces=r.doc_no)


@router.post("/reservations/{id}/release", tags=["reservations"])
async def release_reservation(id: uuid.UUID, body: Empty, a: Act = allow("orders", "manage")):
    """API-RES-006 / FR-062: the quantity returns exactly once."""
    r = await reservations.visible(a, id)
    a.party(r.buyer_id, r.seller_id)
    pool = await lock_pool(a.db, r.pool_id)
    r = await reservations.lock(a, id)
    if r.status == "HELD":
        a.party(r.buyer_id, message="Only the buyer may release an unconfirmed hold")
    assert_transition(RESERVATION_TRANSITIONS, r.status, "RELEASED", "Reservation")
    await capacity.release_hold(a.db, r, pool)
    await capacity.reassess(a.db, pool)
    return await reservations.done(a, r, "RELEASE", reason=body.note)


@router.post("/reservations/{id}/confirm", tags=["reservations"])
async def confirm_reservation(id: uuid.UUID, body: Empty, a: Act = allow("orders", "manage")):
    """API-RES-007: the seller agrees to keep the quantity beyond the deadline until the buyer orders."""
    a.trader()
    r = await reservations.visible(a, id)
    a.party(r.seller_id, message="Only the seller may confirm a hold")
    pool = await lock_pool(a.db, r.pool_id)
    r = await reservations.lock(a, id)
    if r.status == "EXPIRED":
        raise hold_expired()
    assert_transition(RESERVATION_TRANSITIONS, r.status, "CONFIRMED", "Reservation")
    if pool.frozen:
        raise capacity.capacity_changed(pool, ZERO)
    r.status = "CONFIRMED"
    await alerts.queue(a.db, await alerts.members(a.db, r.buyer_id), kind="RESERVATION", title=f"Hold {r.doc_no} confirmed", message="The seller keeps this quantity for you. Place the order to continue.", href=f"/res/reservations?open={r.id}", entity=r)
    return await reservations.done(a, r, "CONFIRM")


@router.get("/reservations/{id}/slip", tags=["reservations"])
async def reservation_slip(id: uuid.UUID, a: Act = allow("orders", "view")):
    """Appendix K reservation slip (PDF)."""
    r = await reservations.visible(a, id)
    d = await reservations.one(a, r)
    s = await get_system_settings(a.db)
    local = r.expires_at.astimezone(clock.LOCAL_TZ).strftime("%d %b %Y %H:%M")
    pdf = render_document_pdf(
        title="RESERVATION SLIP", subtitle=r.doc_no, org_name=s.org_name_en, org_info=s.address,
        meta_lines=[("Status", d["status"]), ("Seller", d.get("seller_label", "")), ("Buyer", d.get("buyer_label", "")), ("Pool", d.get("pool_label", "")), ("Hold expires", f"{local} (Phnom Penh)")],
        headers=["Produce", "Quantity (kg)", f"Price ({r.currency}/kg)", f"Amount ({r.currency})"],
        rows=[[d.get("listing_label", ""), d["quantity"], d["unit_price"], d["amount"]]], totals=[(f"Provisional value ({r.currency})", d["amount"])],
        footer_note="A hold is not a purchase agreement. The quantity returns to availability when the hold expires.",
    )
    return Response(bytes(pdf), media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{r.doc_no}.pdf"', "Cache-Control": "private, no-store"})


# ================================================================ orders
def order_scope(a: Act):
    return None if a.is_staff else or_(Order.buyer_id == a.org_id, Order.seller_id == a.org_id,
                                       Order.id.in_(select(OrderLine.order_id).where(OrderLine.listing_id.in_(_farm_listings(a)))))


async def order_view(a: Act, rows: Sequence[Order]) -> list[dict[str, Any]]:
    lines: dict[uuid.UUID, list[dict[str, Any]]] = {}
    if rows:
        for ln in (await a.db.execute(select(OrderLine).where(OrderLine.order_id.in_([o.id for o in rows])).order_by(OrderLine.reservation_id, OrderLine.revision))).scalars().all():
            lines.setdefault(ln.order_id, []).append(serialize(ln))
    out = []
    for o in rows:
        d = serialize(o)
        d["lines"] = lines.get(o.id, [])
        d["quantity"] = jsonable(sum((Decimal(x["qty"]) for x in d["lines"] if x["state"] == "CURRENT"), ZERO))
        d["my_side"] = "BUYER" if o.buyer_id == a.org_id else "SELLER" if o.seller_id == a.org_id else None
        out.append(d)
    return await add_labels(a.db, out)


orders = Resource(router, "/orders", Order, "orders", ("API-RES-009", "API-RES-011", "API-RES-016"), order_scope, order_view,
                  search=(Order.doc_no, Order.agreement_ref), filters=("status", "kind", "buyer_id", "seller_id", "currency"), sort=("placed_at", "total", "doc_no"))


class OrderNew(Body):
    reservation_id: uuid.UUID


class OrderEdit(Edit):
    agreement_ref: Optional[str] = Field(default=None, max_length=120)


class Cancel(Body):
    reason: Reason
    evidence_ref: Optional[str] = Field(default=None, min_length=3, max_length=255)


async def _placed(a: Act, order: Order) -> dict[str, Any]:
    await a.db.commit()
    return ok(await orders.one(a, order))


@router.post("/orders", status_code=201, tags=["orders"])
async def create_order(body: OrderNew, a: Act = allow("orders", "create")):
    """API-RES-010 / FR-063: converts one active hold. Repeating it returns the same order."""
    order, _ = await order_service.place_order(a, body.reservation_id)
    return await _placed(a, order)


@router.patch("/orders/{id}", tags=["orders"])
async def edit_order(id: uuid.UUID, body: OrderEdit, a: Act = allow("orders", "update")):
    """API-RES-012: reference only. Accepted quantity and price change through order-lines/adjust."""
    o = await orders.lock(a, id)
    a.party(o.buyer_id)
    if o.status not in ("PLACED", "CONFIRMED"):
        raise conflict("INVALID_STATE", "This order can no longer be edited", "ការបញ្ជាទិញនេះមិនអាចកែបានទៀតទេ")
    patch(o, body)
    return await orders.done(a, o, "UPDATE")


@router.post("/orders/{id}/place", tags=["orders"])
async def place_order(id: uuid.UUID, body: Empty, a: Act = allow("orders", "manage")):
    """API-RES-013: {id} is the source hold (converted now) or an order that is already placed (returned unchanged)."""
    mine = a.require_org()
    existing = (await a.db.execute(select(Order).where(Order.id == id, Order.buyer_id == mine))).scalar_one_or_none()
    if existing is not None:
        return ok(await orders.one(a, existing))
    order, _ = await order_service.place_order(a, id)
    return await _placed(a, order)


@router.post("/orders/{id}/confirm", tags=["orders"])
async def confirm_order(id: uuid.UUID, body: Empty, a: Act = allow("orders", "manage")):
    """Seller acknowledgement, PLACED -> CONFIRMED. M09 signatures take over this step for forward agreements."""
    a.trader()
    o = await orders.lock(a, id)
    a.party(o.seller_id, message="Only the seller may confirm this order")
    if await agreement_service.live_agreement(a.db, o.id, "SUBMITTED", "SIGNED"):
        raise conflict("AGREEMENT_PENDING", "The signed agreement confirms this order", "កិច្ចសន្យាដែលបានចុះហត្ថលេខានឹងបញ្ជាក់ការបញ្ជាទិញនេះ")
    await order_service.confirm_order(a, o)
    await alerts.queue(a.db, await alerts.members(a.db, o.buyer_id), kind="ORDER", title=f"Order {o.doc_no} confirmed by the seller", href=f"/res/orders?open={o.id}", entity=o)
    await a.db.commit()
    return ok(await orders.one(a, o))


@router.post("/orders/{id}/cancel", tags=["orders"])
async def cancel_order(id: uuid.UUID, body: Cancel, a: Act = allow("orders", "manage")):
    """API-RES-014 / FR-064"""
    o = await orders.visible(a, id)
    a.party(o.buyer_id, o.seller_id)
    o = await order_service.cancel_order(a, id, body.reason, body.evidence_ref)
    return await orders.done(a, o, "CANCEL", reason=body.reason)


@router.post("/orders/{id}/complete", tags=["orders"])
async def complete_order(id: uuid.UUID, body: Empty, a: Act = allow("orders", "manage")):
    """API-RES-015: only after settlement (M13)."""
    o = await orders.lock(a, id)
    a.party(o.buyer_id, o.seller_id)
    assert_transition(ORDER_TRANSITIONS, o.status, "COMPLETED", "Order")
    o.status = "COMPLETED"
    return await orders.done(a, o, "COMPLETE")


# ================================================================ order lines
async def line_view(a: Act, rows: Sequence[OrderLine]) -> list[dict[str, Any]]:
    cur = {i: c for i, c in (await a.db.execute(select(Order.id, Order.currency).where(Order.id.in_([x.order_id for x in rows])))).all()} if rows else {}
    out = []
    for x in rows:
        d = {**serialize(x), "currency": cur[x.order_id]}
        d["my_turn"] = x.state == "PROPOSED" and x.proposed_by_org != a.org_id
        out.append(d)
    return await add_labels(a.db, out)


order_lines = Resource(router, "/order-lines", OrderLine, "orders", ("API-RES-017", "API-RES-019", "API-RES-023"),
                       lambda a: None if a.is_staff else OrderLine.order_id.in_(select(Order.id).where(order_scope(a))), line_view,
                       search=(OrderLine.grade, OrderLine.reason), filters=("order_id", "listing_id", "state"), sort=("qty", "revision"))


class LineNew(Body):
    order_id: uuid.UUID
    reservation_id: uuid.UUID


class Adjust(Body):
    """On the current line: propose `quantity` + `reason`. On a proposal: answer with `decision`."""

    quantity: Optional[Qty] = None
    reason: Optional[str] = Field(default=None, min_length=3, max_length=500)
    decision: Optional[str] = Field(default=None, pattern="^(ACCEPT|DECLINE)$")


@router.post("/order-lines", status_code=201, tags=["order-lines"])
async def add_line(body: LineNew, a: Act = allow("orders", "create")):
    """API-RES-018: adds another active hold from the same seller in the same currency (SRS 6.5)."""
    mine = a.trader()
    r = await a.find(Reservation, body.reservation_id, Reservation.buyer_id == mine)
    pool = await lock_pool(a.db, r.pool_id)
    o = await orders.lock(a, body.order_id)
    a.party(o.buyer_id)
    r = await a.lock(Reservation, r.id)
    if o.status != "PLACED":
        raise conflict("INVALID_STATE", "Lines can be added only before the seller confirms", "អាចបន្ថែមបានតែមុនពេលអ្នកលក់បញ្ជាក់")
    if r.seller_id != o.seller_id or r.currency != o.currency:
        raise invalid("SPLIT_ORDER_REQUIRED", "One order has one seller and one currency. Place a separate order.", "ការបញ្ជាទិញមួយមានអ្នកលក់មួយ និងរូបិយប័ណ្ណមួយ")
    listing = await a.find(Listing, r.listing_id)
    await capacity.check_mandate(a.db, listing)
    line = await order_service.convert_hold(a, pool, r, o, listing)
    await order_service.recalculate(a, o)
    return await order_lines.done(a, line, "CREATE")


@router.patch("/order-lines/{id}", tags=["order-lines"])
async def edit_line(id: uuid.UUID, body: dict[str, Any], a: Act = allow("orders", "update")):
    """API-RES-020: always refused. Accepted terms change only through an amendment (FR-066)."""
    await order_lines.visible(a, id)
    raise conflict("INVALID_STATE", "Use adjust to propose an amendment", "សូមប្រើការកែសម្រួលដើម្បីស្នើការផ្លាស់ប្តូរ")


async def _line_locked(a: Act, id: uuid.UUID) -> tuple[SupplyPool, Order, OrderLine]:
    x = await order_lines.visible(a, id)
    r = await a.find(Reservation, x.reservation_id)
    pool = await lock_pool(a.db, r.pool_id)
    o = await orders.lock(a, x.order_id)
    return pool, o, await order_lines.lock(a, id)


@router.post("/order-lines/{id}/calculate", tags=["order-lines"])
async def calculate_line(id: uuid.UUID, body: Empty, a: Act = allow("orders", "manage")):
    """API-RES-021 / FR-065: accepted quantity x accepted price, rounded per currency."""
    _, o, x = await _line_locked(a, id)
    a.party(o.buyer_id, o.seller_id)
    if x.state == "CURRENT" and o.status in ("PLACED", "CONFIRMED", "ALLOCATED"):
        await order_service.recalculate(a, o)
    return await order_lines.done(a, x, "CALCULATE", amount=x.amount, extra={"order_total": jsonable(o.total)})


@router.post("/order-lines/{id}/adjust", tags=["order-lines"])
async def adjust_line(id: uuid.UUID, body: Adjust, a: Act = allow("orders", "manage")):
    """API-RES-022 / FR-066: one party proposes, the other accepts. Until then the original quantity is binding."""
    pool, o, x = await _line_locked(a, id)
    mine = a.party(o.buyer_id, o.seller_id)
    other = o.seller_id if mine == o.buyer_id else o.buyer_id
    if o.status not in ("PLACED", "CONFIRMED"):
        raise conflict("INVALID_STATE", "This order can no longer be amended", "ការបញ្ជាទិញនេះមិនអាចកែប្រែបានទៀតទេ", {"current": o.status})
    if x.state == "PROPOSED":
        if body.decision is None:
            raise invalid("DECISION_REQUIRED", "Accept or decline this proposal", "សូមទទួលយក ឬបដិសេធសំណើនេះ")
        if x.proposed_by_org == mine and body.decision == "ACCEPT":
            raise conflict("NOT_YOUR_TURN", "The other party must accept the amendment", "ភាគីម្ខាងទៀតត្រូវទទួលយកការកែប្រែ")
        if body.decision == "DECLINE":
            x.state = "DECLINED"
        else:
            current = await a.find(OrderLine, x.prior_id)
            if current.state != "CURRENT":
                raise conflict("OFFER_SUPERSEDED", "The line changed after this proposal", "ជួរនេះបានផ្លាស់ប្តូរក្រោយសំណើ")
            await order_service.amend_line(a, pool, o, current, x.qty, x.reason or "", {}, x.proposed_by_org, proposal=x)
            await agreement_service.follow_order_change(a, o, x.reason or "Order line amended", x.proposed_by_org, x.created_by)
            await capacity.reassess(a.db, pool)
        await alerts.queue(a.db, await alerts.members(a.db, other), kind="ORDER", title=f"{o.doc_no}: amendment {x.state.lower()}", href=f"/res/orders?open={o.id}", entity=o)
        return await order_lines.done(a, x, body.decision, state=x.state, extra={"order_total": jsonable(o.total)})
    if x.state != "CURRENT":
        raise conflict("INVALID_STATE", "Only the current line can be amended", "អាចកែបានតែជួរបច្ចុប្បន្ន")
    if body.quantity is None or body.reason is None:
        raise invalid("PROPOSAL_REQUIRED", "Enter the new quantity and a reason", "សូមបញ្ចូលបរិមាណថ្មី និងមូលហេតុ")
    if body.quantity == x.qty:
        raise invalid("NO_CHANGE", "The quantity is unchanged", "បរិមាណមិនផ្លាស់ប្តូរ")
    if (await a.db.execute(select(OrderLine.id).where(OrderLine.reservation_id == x.reservation_id, OrderLine.state == "PROPOSED"))).first():
        raise conflict("DUPLICATE_PROPOSAL", "An amendment is already waiting for an answer", "មានការកែប្រែកំពុងរង់ចាំចម្លើយ")
    last = (await a.db.execute(select(OrderLine.revision).where(OrderLine.reservation_id == x.reservation_id).order_by(OrderLine.revision.desc()).limit(1))).scalar_one()
    p = OrderLine(order_id=o.id, reservation_id=x.reservation_id, listing_id=x.listing_id, unit=x.unit, unit_price=x.unit_price, grade=x.grade, snapshot=x.snapshot, qty=body.quantity,
                  amount=capacity.line_total(body.quantity, x.unit_price, o.currency), revision=last + 1, state="PROPOSED", prior_id=x.id, proposed_by_org=mine, reason=body.reason, created_by=a.cu.id)
    a.db.add(p)
    await a.db.flush()
    await alerts.queue(a.db, await alerts.members(a.db, other), kind="ORDER", title=f"{o.doc_no}: amendment to {jsonable(body.quantity)} kg proposed", message=body.reason, href=f"/res/orders?open={o.id}", entity=o)
    return await order_lines.done(a, p, "PROPOSE", reason=body.reason, quantity=p.qty)


# ================================================================ allocations
async def allocation_view(a: Act, rows: Sequence[Allocation]) -> list[dict[str, Any]]:
    info = {i: (str(o), n, s == a.org_id) for i, o, n, s in (await a.db.execute(select(OrderLine.id, Order.id, Order.doc_no, Order.seller_id).join(Order, Order.id == OrderLine.order_id).where(OrderLine.id.in_([x.order_line_id for x in rows])))).all()} if rows else {}
    out = []
    for x in rows:
        order_id, order_no, seller = info[x.order_line_id]
        out.append({**serialize(x, () if seller else ("operation_key",)), "order_id": order_id, "order_label": order_no, "is_seller": seller,
                    "state": "RELEASED" if x.released_at else "ASSIGNED" if x.lot_id else "UNASSIGNED"})
    return await add_labels(a.db, out)


allocations = Resource(router, "/allocations", Allocation, "orders", ("API-RES-024", "API-RES-026", "API-RES-030"),
                       lambda a: None if a.is_staff else Allocation.reservation_id.in_(select(Reservation.id).where(reservation_scope(a))), allocation_view,
                       filters=("reservation_id", "lot_id", "order_line_id"), sort=("committed_at", "quantity"))


class AllocationNew(Body):
    order_line_id: uuid.UUID
    quantity: Qty


class AllocationEdit(Edit):
    quantity: Optional[Qty] = None


class AssignLot(Body):
    lot_id: uuid.UUID
    quantity: Optional[Qty] = None


class ReleaseAllocation(Body):
    reason: Reason
    replacement_lot_id: Optional[uuid.UUID] = None


@router.post("/allocations", status_code=201, tags=["allocations"])
async def create_allocation(body: AllocationNew, a: Act = allow("orders", "create")):
    """API-RES-025: confirmation already creates the demand rows, so this only fills an uncovered remainder."""
    _, o, line = await _line_locked(a, body.order_line_id)
    a.party(o.buyer_id, o.seller_id)
    if o.status != "CONFIRMED" or line.state != "CURRENT":
        raise conflict("INVALID_STATE", "The order must be confirmed first", "ការបញ្ជាទិញត្រូវបញ្ជាក់ជាមុន")
    covered = sum((x.quantity for x in await order_service.line_allocations(a, line)), ZERO)
    if covered + body.quantity > line.qty:
        raise conflict("DUPLICATE_ALLOCATION", "The line quantity is already covered", "បរិមាណជួរនេះត្រូវបានគ្របដណ្តប់រួចហើយ", {"uncovered": jsonable(line.qty - covered)})
    x = order_service.pending_allocation(line, body.quantity, a.cu.id)
    a.db.add(x)
    return await allocations.done(a, x, "CREATE", quantity=x.quantity)


async def _allocation_locked(a: Act, id: uuid.UUID) -> tuple[SupplyPool, Order, OrderLine, Allocation]:
    x = await allocations.visible(a, id)
    line = await a.find(OrderLine, x.order_line_id)
    r = await a.find(Reservation, x.reservation_id)
    pool = await lock_pool(a.db, r.pool_id)
    o = await a.lock(Order, line.order_id)
    return pool, o, line, await allocations.lock(a, id)


@router.patch("/allocations/{id}", tags=["allocations"])
async def edit_allocation(id: uuid.UUID, body: AllocationEdit, a: Act = allow("orders", "update")):
    """API-RES-027: reduce an unassigned demand row."""
    _, o, line, x = await _allocation_locked(a, id)
    a.party(o.buyer_id, o.seller_id)
    if x.lot_id or x.released_at or o.status != "CONFIRMED":
        raise conflict("INVALID_STATE", "Only an unassigned row can change", "អាចកែបានតែជួរដែលមិនទាន់កំណត់ឡូតិ៍")
    if body.quantity is None or body.quantity > x.quantity:
        raise invalid("ALLOCATION_EXCEEDS", "The quantity can only be reduced here", "អាចកាត់បន្ថយបរិមាណបានតែប៉ុណ្ណោះ")
    patch(x, body)
    return await allocations.done(a, x, "UPDATE", quantity=x.quantity)


async def _use_lot(a: Act, pool: SupplyPool, o: Order, line: OrderLine, lot_id: uuid.UUID, quantity: Optional[Decimal], wanted: Decimal) -> tuple[Lot, Decimal]:
    """FR-067 / FR-068. The pool lock serializes every allocation of the pool's lots."""
    await a.db.execute(update(Lot).where(Lot.id == lot_id).values(state=Lot.state).execution_options(synchronize_session=False))
    lot = await a.lock(Lot, lot_id, Lot.pool_id == pool.id)
    if lot.state != "RELEASED":
        raise conflict("INVALID_STATE", "Release the lot before assigning it", "សូមបញ្ចេញឡូតិ៍មុនពេលកំណត់")
    if lot.grade != line.grade:
        raise conflict("GRADE_MISMATCH", f"The order needs grade {line.grade}", f"ការបញ្ជាទិញត្រូវការចំណាត់ថ្នាក់ {line.grade}")
    free = await lot_free(a.db, lot)
    q = quantity if quantity is not None else min(free, wanted)
    if q > wanted:
        raise invalid("ALLOCATION_EXCEEDS", f"The order needs {jsonable(wanted)} kg", f"ការបញ្ជាទិញត្រូវការ {jsonable(wanted)} គ.ក្រ", {"needed": jsonable(wanted)})
    if q <= 0 or q > free:
        raise conflict("LOT_BALANCE_EXCEEDED", "The lot does not have enough usable weight", "ឡូតិ៍មិនមានទម្ងន់ប្រើបានគ្រប់គ្រាន់", {"free": jsonable(free)})
    if line.snapshot.get("mode") != "FORWARD":
        # Ready-stock sales may use only what forward promises do not need.
        owed = ZERO
        for fo, fl in await capacity.pool_orders(a.db, pool.id):
            if fl.snapshot.get("mode") == "FORWARD" and fl.grade == lot.grade and fo.id != o.id:
                owed += fl.qty - sum((z.quantity for z in await order_service.line_allocations(a, fl) if z.lot_id), ZERO)
        stock = ZERO
        for other in (await a.db.execute(select(Lot).where(Lot.pool_id == pool.id, Lot.state == "RELEASED", Lot.grade == lot.grade))).scalars().all():
            stock += await lot_free(a.db, other)
        if stock - q < owed:
            raise conflict("FORWARD_PRIORITY", "This weight is protected for earlier forward orders", "ទម្ងន់នេះត្រូវបានការពារសម្រាប់ការបញ្ជាទិញមុន", {"protected": jsonable(owed)})
    return lot, q


@router.post("/allocations/{id}/assign", tags=["allocations"])
async def assign_allocation(id: uuid.UUID, body: AssignLot, a: Act = allow("orders", "manage")):
    """API-RES-028 / FR-067: the seller assigns a measured lot; a partial assignment leaves the rest open."""
    pool, o, line, x = await _allocation_locked(a, id)
    a.party(o.seller_id, message="Only the seller assigns lots")
    if o.status != "CONFIRMED" or x.lot_id or x.released_at:
        raise conflict("INVALID_STATE", "This row is not waiting for a lot", "ជួរនេះមិនកំពុងរង់ចាំឡូតិ៍ទេ")
    lot, q = await _use_lot(a, pool, o, line, body.lot_id, body.quantity, x.quantity)
    if q < x.quantity:
        a.db.add(order_service.pending_allocation(line, x.quantity - q, a.cu.id))
    x.lot_id, x.quantity, x.committed_at, x.operation_key = lot.id, q, clock.now(), f"{a.cu.id}:{a.operation_key}"[:120]
    await order_service.mark_allocated(a, o)
    return await allocations.done(a, x, "ASSIGN", quantity=q, lot=lot.lot_code, extra={"order_status": o.status})


@router.post("/allocations/{id}/release", tags=["allocations"])
async def release_allocation(id: uuid.UUID, body: ReleaseAllocation, a: Act = allow("orders", "manage")):
    """API-RES-029: a fully allocated order needs a replacement lot, because it cannot move back to CONFIRMED."""
    pool, o, line, x = await _allocation_locked(a, id)
    a.party(o.seller_id, message="Only the seller releases lots")
    if x.released_at or not x.lot_id or o.status not in ("CONFIRMED", "ALLOCATED"):
        raise conflict("INVALID_STATE", "Only an assigned lot can be released", "អាចដោះលែងបានតែឡូតិ៍ដែលបានកំណត់")
    if o.status == "ALLOCATED" and body.replacement_lot_id is None:
        raise conflict("REPLACEMENT_REQUIRED", "Choose a replacement lot for a fully allocated order", "សូមជ្រើសឡូតិ៍ជំនួស")
    from app.services.fulfilment_service import assigned_quantity, loaded_quantity

    if await assigned_quantity(a.db, o.id, x.lot_id) - x.quantity < await loaded_quantity(a.db, o.id, x.lot_id):
        raise conflict("LOT_LOADED", "This lot is on a shipment. Remove it from the load first.", "ឡូតិ៍នេះនៅលើការដឹកជញ្ជូន។ សូមដកវាចេញពីទំនិញជាមុន។")
    x.released_at = clock.now()
    await a.db.flush()
    n = order_service.pending_allocation(line, x.quantity, a.cu.id)
    if body.replacement_lot_id is not None:
        lot, q = await _use_lot(a, pool, o, line, body.replacement_lot_id, x.quantity, x.quantity)
        n.lot_id, n.committed_at = lot.id, clock.now()
    a.db.add(n)
    return await allocations.done(a, x, "RELEASE", reason=body.reason)


__all__ = ["router", "orders", "reservations", "and_", "unavailable"]
