"""M10 Produce lots and traceability: lots, weighings, movements, lot links."""
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional, Sequence
import uuid

from fastapi import APIRouter, Response
from pydantic import Field
from sqlalchemy import or_, select

from app.api.v1.farming import Empty, season_authority
from app.api.v1.harvest import live_season
from app.api.v1.orders import order_scope
from app.core import clock
from app.core.act import Act, allow, invalid, unavailable
from app.core.exceptions import conflict
from app.models.contract import LotLink, Movement, Weighing
from app.models.farming import Crop, Farm, Season
from app.models.fulfilment import Cargo, Shipment
from app.models.harvest import Lot, SupplyPool
from app.models.kf_base import ZERO
from app.models.trade import Allocation, Order, OrderLine
from app.schemas.common import ok
from app.services import badges, stock
from app.services.capacity import lock_pool, lot_free, my_season_ids
from app.services.common import get_system_settings
from app.services.export_service import render_document_pdf
from app.services.resource import Body, Edit, Qty, Qty0, Reason, Resource, add_labels, jsonable, next_doc_no, patch, serialize, utc

router = APIRouter()
UNITS = {"kg": Decimal(1), "tonne": Decimal(1000)}  # LOC-05


def own_lot_ids(a: Act):
    return select(Lot.id).where(Lot.season_id.in_(my_season_ids(a.org_id)))


def lot_scope(a: Act):
    """Growers see their lots. Buyers see the lots assigned to their orders, drivers the lots they carry."""
    if a.is_staff:
        return None
    bought = select(Allocation.lot_id).join(OrderLine, OrderLine.id == Allocation.order_line_id).where(Allocation.lot_id.is_not(None), OrderLine.order_id.in_(select(Order.id).where(order_scope(a))))
    carried = select(Cargo.lot_id).join(Shipment, Shipment.id == Cargo.shipment_id).where(Shipment.carrier_id == a.cu.id)
    return or_(Lot.season_id.in_(my_season_ids(a.org_id)), Lot.id.in_(bought), Lot.id.in_(carried))


def visible_lot_ids(a: Act):
    w = lot_scope(a)
    return select(Lot.id) if w is None else select(Lot.id).where(w)


# ================================================================ lots
async def lot_view(a: Act, rows: Sequence[Lot]) -> list[dict[str, Any]]:
    held = await stock.balances(a.db, [x.id for x in rows])
    parents = {c: p for c, p in (await a.db.execute(select(LotLink.child_id, Lot.lot_code).join(Lot, Lot.id == LotLink.parent_id).where(LotLink.child_id.in_([x.id for x in rows])))).all()} if rows else {}
    mine = set((await a.db.execute(own_lot_ids(a))).scalars().all()) if a.org_id else set()
    certified = await badges.of_lots(a.db, rows)
    out = []
    for x in rows:
        on = held[x.id]
        out.append({**serialize(x), "free": jsonable(await lot_free(a.db, x)), "qr_ref": f"KF:{x.lot_code}", "at_farm": jsonable(on.get("FARM", ZERO)), "in_transit": jsonable(on.get("TRANSIT", ZERO)),
                    "with_buyer": jsonable(on.get("BUYER", ZERO)), "parent_label": parents.get(x.id), "is_mine": x.id in mine, "badges": certified.get(x.id, [])})
    return await add_labels(a.db, out)


lots = Resource(router, "/lots", Lot, "lots", ("API-LOT-001", "API-LOT-002", "API-LOT-005"), lot_scope, lot_view,
                search=(Lot.lot_code, Lot.location), filters=("season_id", "pool_id", "state", "grade"), sort=("harvest_on", "lot_code"))


class LotNew(Body):
    season_id: uuid.UUID
    harvest_on: date
    grade: str = Field(min_length=1, max_length=20)
    gross: Qty
    tare: Qty0
    location: str = Field(min_length=2, max_length=150)
    device_ref: str = Field(default="MANUAL", min_length=2, max_length=80)


@router.post("/lots/register", tags=["lots"])
async def register_lot(body: LotNew, a: Act = allow("lots", "manage")):
    """API-LOT-004 / FR-079: net = gross - tare. Physical backing inside the season ceiling, never added to it."""
    season = await live_season(a, body.season_id)
    pool = (await a.db.execute(select(SupplyPool).where(SupplyPool.season_id == season.id))).scalar_one_or_none()
    if pool is None:
        raise conflict("INVALID_STATE", "Publish a forecast for this season first", "សូមផ្សព្វផ្សាយព្យាករណ៍សម្រាប់រដូវនេះជាមុន")
    if pool.phase == "FINAL":
        raise conflict("HARVEST_FINAL", "Picking is closed for this season", "ការប្រមូលផលរដូវនេះបានបិទហើយ")
    net = _net(body.gross, body.tare)
    if not season.planted_on <= body.harvest_on <= clock.today():
        raise invalid("INVALID_DATE", "The harvest date is not valid", "កាលបរិច្ឆេទប្រមូលផលមិនត្រឹមត្រូវ")
    crop = await a.find(Crop, season.crop_id)
    if body.grade not in crop.grade_scheme:
        raise invalid("INVALID_GRADE", f"Use one of: {', '.join(crop.grade_scheme)}", "ចំណាត់ថ្នាក់មិនត្រឹមត្រូវ")
    if season.status == "OPEN":
        season.status = "HARVESTING"
        await a.audit("HARVEST", season)
    lot = Lot(lot_code=await next_doc_no(a.db, "LOT"), pool_id=pool.id, measured=net, usable=net, created_by=a.cu.id, **body.model_dump(exclude={"device_ref"}))
    a.db.add(lot)
    await a.db.flush()
    a.db.add(Weighing(lot_id=lot.id, gross=body.gross, tare=body.tare, net=net, device_ref=body.device_ref, measured_at=clock.now(), purpose="STOCK", actor_id=a.cu.id, created_by=a.cu.id))
    await stock.post(a.db, lot, net, "HARVEST", stock.FARM, lot.location, f"harvest:{lot.id}", a.cu.id)
    return await lots.done(a, lot, "REGISTER", measured=net)


def _net(gross: Decimal, tare: Decimal) -> Decimal:
    if gross - tare <= 0:
        raise invalid("MASS_IMBALANCE", "Gross weight must exceed the tare", "ទម្ងន់សរុបត្រូវលើសទម្ងន់សំបក")
    return gross - tare


@router.post("/lots/{id}/release", tags=["lots"])
async def release_lot(id: uuid.UUID, body: Empty, a: Act = allow("lots", "manage")):
    """API-LOT-003 / FR-080: the ledger must equal the scale reading. Forward orders keep the first claim (FR-067)."""
    lot = await lots.lock(a, id)
    await season_authority(a, await a.find(Season, lot.season_id))
    if lot.state != "REGISTERED":
        raise conflict("INVALID_STATE", "The lot is already released", "ឡូតិ៍នេះបានបញ្ចេញរួចហើយ")
    on_hand = (await stock.balances(a.db, [lot.id]))[lot.id].get(stock.FARM, ZERO)
    if on_hand != lot.usable or lot.usable <= 0:
        raise conflict("MASS_IMBALANCE", "The stock ledger and the scale reading differ", "បញ្ជីស្តុក និងទម្ងន់ជញ្ជីងមិនស្មើគ្នា", {"ledger": jsonable(on_hand), "usable": jsonable(lot.usable)})
    lot.state = "RELEASED"
    return await lots.done(a, lot, "RELEASE", state=lot.state)


# ================================================================ weighings
async def weighing_view(a: Act, rows: Sequence[Weighing]) -> list[dict[str, Any]]:
    newer = set((await a.db.execute(select(Weighing.supersedes_id).where(Weighing.supersedes_id.in_([x.id for x in rows])))).scalars().all()) if rows else set()
    stock_net = {i: m for i, m in (await a.db.execute(select(Lot.id, Lot.measured).where(Lot.id.in_([x.lot_id for x in rows])))).all()} if rows else {}
    mine = set((await a.db.execute(own_lot_ids(a))).scalars().all()) if a.org_id else set()
    out = []
    for x in rows:
        d = serialize(x, () if a.is_staff or x.lot_id in mine else ("actor_id", "created_by"))
        d.update(state="CORRECTED" if x.id in newer else "CURRENT", is_mine=x.lot_id in mine, variance=jsonable(x.net - stock_net[x.lot_id]) if x.purpose == "CHECK" else None)
        out.append(d)
    return await add_labels(a.db, out)


weighings = Resource(router, "/weighings", Weighing, "lots", ("API-LOT-006", "API-LOT-007", ""), lambda a: None if a.is_staff else Weighing.lot_id.in_(visible_lot_ids(a)), weighing_view,
                     search=(Weighing.device_ref,), filters=("lot_id", "purpose"), sort=("measured_at", "net"), default_sort="-measured_at")


class Reading(Body):
    gross: Qty
    tare: Qty0
    unit: str = Field(default="kg", pattern="^(kg|tonne)$")
    device_ref: str = Field(min_length=2, max_length=80)
    measured_at: Optional[datetime] = None

    def row(self, a: Act, lot: Lot, purpose: str, **kw: Any) -> Weighing:
        f = UNITS[self.unit]
        gross, tare = self.gross * f, self.tare * f
        at = utc(self.measured_at) if self.measured_at else clock.now()
        if at > clock.now():
            raise invalid("INVALID_DATE", "The reading cannot be in the future", "ពេលវេលាថ្លឹងមិនអាចជាអនាគតទេ")
        return Weighing(lot_id=lot.id, gross=gross, tare=tare, net=_net(gross, tare), entered_unit=self.unit, device_ref=self.device_ref, measured_at=at, purpose=purpose, actor_id=a.cu.id, created_by=a.cu.id, **kw)


class WeighingNew(Reading):
    lot_id: uuid.UUID


class WeighingCorrect(Reading):
    reason: Reason


@router.post("/weighings/record", tags=["weighings"])
async def record_weighing(body: WeighingNew, a: Act = allow("lots", "manage")):
    """API-LOT-009 / FR-081: a check reading. It shows the difference; only a correction changes stock."""
    lot = await lots.visible(a, body.lot_id)
    if not a.is_staff:
        await season_authority(a, await a.find(Season, lot.season_id))
    w = body.row(a, lot, "CHECK")
    a.db.add(w)
    return await weighings.done(a, w, "WEIGH", net=w.net)


@router.post("/weighings/{id}/correct", tags=["weighings"])
async def correct_weighing(id: uuid.UUID, body: WeighingCorrect, a: Act = allow("lots", "manage")):
    """API-LOT-008 / FR-082: a linked revision. The original reading stays as it was."""
    w = await weighings.visible(a, id)
    lot = await a.find(Lot, w.lot_id)
    await season_authority(a, await a.find(Season, lot.season_id))
    pool = await lock_pool(a.db, lot.pool_id)
    lot = await a.lock(Lot, lot.id)
    if (await a.db.execute(select(Weighing.id).where(Weighing.supersedes_id == w.id))).first():
        raise conflict("INVALID_STATE", "A newer reading already replaces this one", "មានការថ្លឹងថ្មីជំនួសរួចហើយ")
    if w.purpose == "STOCK" and (await a.db.execute(select(LotLink.id).where(or_(LotLink.parent_id == lot.id, LotLink.child_id == lot.id), LotLink.state == "POSTED"))).first():
        raise conflict("INVALID_STATE", "A split lot can no longer be weighed again", "ឡូតិ៍ដែលបានបំបែកមិនអាចកែទម្ងន់បានទៀតទេ")
    new = body.row(a, lot, w.purpose, supersedes_id=w.id, reason=body.reason)
    a.db.add(new)
    await a.db.flush()
    delta = new.net - w.net
    if w.purpose == "STOCK" and delta != 0:
        await stock.resize(a.db, pool, lot, delta)
        await stock.post(a.db, lot, delta, "CORRECTION", stock.FARM, lot.location, f"weighing:{new.id}", a.cu.id, body.reason)
        lot.gross, lot.tare, lot.measured = new.gross, new.tare, new.net
    return await weighings.done(a, new, "CORRECT", reason=body.reason, net=new.net, prior_net=w.net)


@router.get("/weighings/{id}/ticket", tags=["weighings"])
async def weigh_ticket(id: uuid.UUID, a: Act = allow("lots", "view")):
    """Appendix K weigh ticket (PDF)."""
    d = await weighings.one(a, w := await weighings.visible(a, id))
    s = await get_system_settings(a.db)
    pdf = render_document_pdf(
        title="WEIGH TICKET", subtitle=d["lot_label"], org_name=s.org_name_en, org_info=s.address,
        meta_lines=[("Lot", d["lot_label"]), ("Scale", w.device_ref), ("Time", w.measured_at.astimezone(clock.LOCAL_TZ).strftime("%d %b %Y %H:%M")), ("Operator", d.get("actor_label", "-")),
                    ("Reading", d["state"]), ("Corrects", str(w.supersedes_id or "-"))],
        headers=["Gross (kg)", "Tare (kg)", "Net (kg)"], rows=[[d["gross"], d["tare"], d["net"]]], totals=[("Net (kg)", d["net"])], footer_note=w.reason or "", paper_size="A5")
    return Response(bytes(pdf), media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{d["lot_label"]}.pdf"', "Cache-Control": "private, no-store"})


# ================================================================ movements
MANUAL = ("LOSS", "SAMPLE", "DISPOSAL")


async def movement_view(a: Act, rows: Sequence[Movement]) -> list[dict[str, Any]]:
    undone = set((await a.db.execute(select(Movement.reversal_id).where(Movement.reversal_id.in_([x.id for x in rows])))).scalars().all()) if rows else set()
    mine = set((await a.db.execute(own_lot_ids(a))).scalars().all()) if a.org_id else set()
    return await add_labels(a.db, [{**serialize(x, () if a.is_staff or x.lot_id in mine else ("event_key", "created_by")), "reversed": x.id in undone, "is_mine": x.lot_id in mine,
                                    "can_reverse": x.reason in MANUAL and x.id not in undone and x.lot_id in mine} for x in rows])


movements = Resource(router, "/movements", Movement, "lots", ("API-LOT-010", "API-LOT-011", ""), lambda a: None if a.is_staff else Movement.lot_id.in_(visible_lot_ids(a)), movement_view,
                     search=(Movement.reason, Movement.location), filters=("lot_id", "reason", "custody"), sort=("at_time",), default_sort="-at_time")


class MovementNew(Body):
    lot_id: uuid.UUID
    reason: str = Field(pattern="^(LOSS|SAMPLE|DISPOSAL)$")
    quantity: Qty
    note: Reason


class WithReason(Body):
    reason: Reason


async def _own_lot(a: Act, id: uuid.UUID) -> tuple[SupplyPool, Lot]:
    lot = await lots.visible(a, id)
    await season_authority(a, await a.find(Season, lot.season_id))
    pool = await lock_pool(a.db, lot.pool_id)
    return pool, await a.lock(Lot, lot.id)


@router.post("/movements/record", tags=["movements"])
async def record_movement(body: MovementNew, a: Act = allow("lots", "manage")):
    """API-LOT-013 / FR-083: stock that leaves the farm without a sale. Trade movements are posted by shipment and grading."""
    pool, lot = await _own_lot(a, body.lot_id)
    await stock.resize(a.db, pool, lot, -body.quantity)
    m = await stock.post(a.db, lot, -body.quantity, body.reason, stock.FARM, lot.location, f"manual:{a.cu.id}:{a.operation_key}", a.cu.id, body.note)
    return await movements.done(a, m, body.reason, reason=body.note, delta=m.delta)


@router.post("/movements/{id}/reverse", tags=["movements"])
async def reverse_movement(id: uuid.UUID, body: WithReason, a: Act = allow("lots", "manage")):
    """API-LOT-012: appends the opposite event once. The first event stays."""
    m = await movements.visible(a, id)
    pool, lot = await _own_lot(a, m.lot_id)
    if m.reason not in MANUAL:
        raise conflict("INVALID_STATE", "Trade and scale movements are corrected at their source", "ចលនានេះត្រូវកែនៅប្រភពរបស់វា")
    if (await a.db.execute(select(Movement.id).where(Movement.reversal_id == m.id))).first():
        raise conflict("INVALID_STATE", "This movement is already reversed", "ចលនានេះត្រូវបានត្រឡប់រួចហើយ")
    await stock.resize(a.db, pool, lot, -m.delta)
    back = await stock.post(a.db, lot, -m.delta, "REVERSAL", m.custody, m.location, f"reverse:{m.id}", a.cu.id, body.reason, reversal_id=m.id)
    return await movements.done(a, back, "REVERSE", reason=body.reason, delta=back.delta)


# ================================================================ lot links
async def link_view(a: Act, rows: Sequence[LotLink]) -> list[dict[str, Any]]:
    codes = {i: c for i, c in (await a.db.execute(select(Lot.id, Lot.lot_code).where(Lot.id.in_([y for x in rows for y in (x.parent_id, x.child_id)])))).all()} if rows else {}
    mine = set((await a.db.execute(own_lot_ids(a))).scalars().all()) if a.org_id else set()
    return [{**serialize(x), "parent_label": codes[x.parent_id], "child_label": codes[x.child_id], "is_mine": x.parent_id in mine} for x in rows]


lot_links = Resource(router, "/lot-links", LotLink, "lots", ("API-LOT-014", "API-LOT-016", "API-LOT-020"), lambda a: None if a.is_staff else LotLink.child_id.in_(visible_lot_ids(a)), link_view,
                     search=(LotLink.event_ref,), filters=("parent_id", "child_id", "state"), sort=("quantity",))


class LinkNew(Body):
    parent_id: uuid.UUID
    quantity: Qty
    event_ref: str = Field(default="PACKING", min_length=2, max_length=120)


class LinkEdit(Edit):
    quantity: Optional[Qty] = None
    event_ref: Optional[str] = Field(default=None, min_length=2, max_length=120)


class Split(Body):
    parts: list[Qty] = Field(default=[], max_length=50)
    event_ref: str = Field(default="PACKING", min_length=2, max_length=120)


async def _tag(a: Act, parent: Lot, qty: Decimal, event_ref: str) -> LotLink:
    """A child lot with its own code. It carries no weight until the split is posted."""
    child = Lot(lot_code=await next_doc_no(a.db, "LOT"), season_id=parent.season_id, pool_id=parent.pool_id, harvest_on=parent.harvest_on, grade=parent.grade, gross=ZERO, tare=ZERO, measured=ZERO, usable=ZERO,
                location=parent.location, state="DRAFT", created_by=a.cu.id)
    a.db.add(child)
    await a.db.flush()
    link = LotLink(parent_id=parent.id, child_id=child.id, quantity=qty, event_ref=event_ref, created_by=a.cu.id)
    a.db.add(link)
    await a.db.flush()
    return link


@router.post("/lot-links", status_code=201, tags=["lot-links"])
async def create_link(body: LinkNew, a: Act = allow("lots", "create")):
    """API-LOT-015: prepares a tagged package. Nothing moves until the split."""
    _, parent = await _own_lot(a, body.parent_id)
    if parent.state == "DRAFT":
        raise conflict("INVALID_STATE", "Post the parent split first", "សូមបញ្ជាក់ការបំបែកឡូតិ៍មេជាមុន")
    return await lot_links.done(a, await _tag(a, parent, body.quantity, body.event_ref), "CREATE", quantity=body.quantity)


@router.patch("/lot-links/{id}", tags=["lot-links"])
async def edit_link(id: uuid.UUID, body: LinkEdit, a: Act = allow("lots", "update")):
    """API-LOT-017"""
    x = await lot_links.visible(a, id)
    await _own_lot(a, x.parent_id)
    x = await lot_links.lock(a, id)
    if x.state != "DRAFT":
        raise conflict("INVALID_STATE", "A posted split cannot change", "ការបំបែកដែលបានបញ្ជាក់មិនអាចកែបានទេ")
    patch(x, body)
    return await lot_links.done(a, x, "UPDATE", quantity=x.quantity)


@router.post("/lot-links/{id}/split", tags=["lot-links"])
async def split_lot(id: uuid.UUID, body: Split, a: Act = allow("lots", "manage")):
    """API-LOT-018 / FR-085 / FR-087: {id} is a prepared link, or a lot with the new `parts`. All parts post together or none."""
    draft = (await a.db.execute(select(LotLink).where(LotLink.id == id))).scalar_one_or_none()
    pool, parent = await _own_lot(a, draft.parent_id if draft else id)
    links: list[LotLink] = []
    if draft:
        draft = await a.lock(LotLink, draft.id)
        if draft.state != "DRAFT":
            raise conflict("INVALID_STATE", "This split is already posted", "ការបំបែកនេះបានបញ្ជាក់រួចហើយ")
        links.append(draft)
    elif not body.parts:
        raise invalid("VALUE_REQUIRED", "Enter the weight of each package", "សូមបញ្ចូលទម្ងន់នៃកញ្ចប់នីមួយៗ")
    if parent.state == "DRAFT":
        raise unavailable()
    total, free = sum((x.quantity for x in links), ZERO) + sum(body.parts, ZERO), await lot_free(a.db, parent)
    if total > free:
        raise invalid("MASS_IMBALANCE", f"The parts weigh {jsonable(total)} kg but only {jsonable(free)} kg is unassigned", f"កញ្ចប់សរុប {jsonable(total)} គ.ក្រ លើស {jsonable(free)} គ.ក្រ", {"parts": jsonable(total), "free": jsonable(free)})
    links += [await _tag(a, parent, q, body.event_ref) for q in body.parts]
    for x in links:
        child = await a.lock(Lot, x.child_id)
        child.gross = child.measured = child.usable = x.quantity
        child.state, x.state = parent.state, "POSTED"
        parent.usable -= x.quantity
        await a.db.flush()
        await stock.post(a.db, parent, -x.quantity, "SPLIT_OUT", stock.FARM, parent.location, f"split:{x.id}:out", a.cu.id, x.event_ref)
        await stock.post(a.db, child, x.quantity, "SPLIT_IN", stock.FARM, child.location, f"split:{x.id}:in", a.cu.id, x.event_ref)
        a.db.add(Weighing(lot_id=child.id, gross=x.quantity, tare=ZERO, net=x.quantity, device_ref="SPLIT", measured_at=clock.now(), purpose="STOCK", actor_id=a.cu.id, created_by=a.cu.id))
        await a.audit("SPLIT", x, quantity=x.quantity, parent=parent.lot_code, child=child.lot_code)
    await a.audit("SPLIT", parent, parts=[x.quantity for x in links])
    await a.db.commit()
    shown = await link_view(a, links)
    return ok({**shown[0], "links": shown, "parent_usable": jsonable(parent.usable)})


async def trace(a: Act, lot: Lot) -> dict[str, Any]:
    """FR-086: child to parent to season to farm, with public names only."""
    chain, _ = await stock.family(a.db, lot.id)
    by_id = {x.id: x for x in (await a.db.execute(select(Lot).where(Lot.id.in_(chain)))).scalars().all()}
    season = await a.find(Season, lot.season_id)
    farm, crop = await a.find(Farm, season.farm_id), await a.find(Crop, season.crop_id)
    reading = await stock.current_reading(a.db, chain[-1])
    events = (await a.db.execute(select(Movement).where(Movement.lot_id.in_(chain)).order_by(Movement.at_time, Movement.created_at))).scalars().all()
    trips = (await a.db.execute(select(Shipment.doc_no, Shipment.status, Shipment.dispatched_at, Shipment.delivered_at, Cargo.quantity).join(Cargo, Cargo.shipment_id == Shipment.id)
                                .where(Cargo.lot_id == lot.id, Cargo.removed_at.is_(None), Shipment.dispatched_at.is_not(None)).order_by(Shipment.dispatched_at))).all()
    return jsonable({
        "lot_id": lot.id, "lot_code": lot.lot_code, "qr_ref": f"KF:{lot.lot_code}", "grade": lot.grade, "harvest_on": lot.harvest_on, "weight": lot.measured,
        "path": [{"lot_id": i, "lot_code": by_id[i].lot_code, "weight": by_id[i].measured, "state": by_id[i].state} for i in chain],
        "season": {"doc_no": season.doc_no, "planted_on": season.planted_on}, "crop": {"name_en": crop.name_en, "name_km": crop.name_km, "variety": crop.variety, "grade_spec": crop.grade_scheme.get(lot.grade)},
        "farm": {"display_name": farm.display_name, "province": farm.province, "public_area": farm.public_area, "verified": farm.verified},
        "badges": (await badges.of_lots(a.db, [lot]))[lot.id],
        "weighed": {"net": reading.net, "at": reading.measured_at} if reading else None,
        "events": [{"lot_code": by_id[m.lot_id].lot_code, "reason": m.reason, "custody": m.custody, "delta": m.delta, "at": m.at_time} for m in events],
        "shipments": [{"doc_no": n, "status": s, "dispatched_at": d, "delivered_at": e, "quantity": q} for n, s, d, e, q in trips],
    })


@router.post("/lot-links/{id}/trace", tags=["lot-links"])
async def trace_link(id: uuid.UUID, body: Empty, a: Act = allow("lots", "view")):
    """API-LOT-019 / FR-086: read-only, so a buyer may trace what it bought. {id} is a link or a lot."""
    link = (await a.db.execute(select(LotLink).where(LotLink.id == id))).scalar_one_or_none()
    return ok(await trace(a, await lots.visible(a, link.child_id if link else id)))


__all__ = ["router", "lots", "trace", "visible_lot_ids"]
