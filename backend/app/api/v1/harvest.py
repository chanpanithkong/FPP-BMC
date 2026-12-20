"""M04 Harvest forecasting and capacity, and the part of M10 (lots) that order allocation needs."""
from datetime import date
from decimal import Decimal
from typing import Any, Optional, Sequence
import uuid

from fastapi import APIRouter, Response
from pydantic import Field
from sqlalchemy import func, or_, select

from app.api.v1.farming import Empty, farms, season_authority, seasons
from app.core import clock
from app.core.config import get_settings
from app.core.act import Act, allow, invalid
from app.core.exceptions import conflict
from app.models.farming import SEASON_TRANSITIONS, Crop, Farm, Season
from app.models.harvest import FORECAST_TRANSITIONS, SHORTFALL_TRANSITIONS, Forecast, Lot, Readiness, Shortfall, SupplyPool
from app.models.market import Listing
from app.models.trade import COMMITTED_ORDER_STATES, Order, OrderLine, Reservation
from app.services import agreement_service, alerts, capacity, watch
from app.services.capacity import ceiling, lock_pool, my_season_ids, reassess
from app.services.common import assert_transition, get_system_settings
from app.services.export_service import render_document_pdf
from app.services.resource import Body, Edit, Measured, Qty, Qty0, Rate01, Reason, Resource, add_labels, jsonable, next_doc_no, patch, serialize

router = APIRouter()


# ================================================================ forecasts
async def _mine(a: Act) -> set[uuid.UUID]:
    return set((await a.db.execute(my_season_ids(a.org_id))).scalars().all())


async def current_readiness(db: Any, forecast_ids: list[uuid.UUID]) -> dict[uuid.UUID, Readiness]:
    rows = (await db.execute(select(Readiness).where(Readiness.forecast_id.in_(forecast_ids), Readiness.confirmed_at.is_not(None), Readiness.withdrawn_at.is_(None)))).scalars().all() if forecast_ids else []
    return {r.forecast_id: r for r in rows}


async def forecast_view(a: Act, rows: Sequence[Forecast]) -> list[dict[str, Any]]:
    mine = await _mine(a)
    ready = await current_readiness(a.db, [f.id for f in rows])
    pools = {p.forecast_id: p for p in (await a.db.execute(select(SupplyPool).where(SupplyPool.forecast_id.in_([f.id for f in rows])))).scalars().all()} if rows else {}
    crop = {s: f"{n} {v}" for s, n, v in (await a.db.execute(select(Season.id, Crop.name_en, Crop.variety).join(Crop, Crop.id == Season.crop_id).where(Season.id.in_([f.season_id for f in rows])))).all()} if rows else {}
    out = []
    for f in rows:
        own = a.is_staff or f.season_id in mine
        d = serialize(f, () if own else ("method_notes", "reserve_rate", "created_by", "updated_by"))
        d["crop_label"] = crop.get(f.season_id)
        d["capacity"] = jsonable(ceiling(f.estimate, f.reserve_rate))
        d["ready"] = f.id in ready
        d["ready_on"] = jsonable(ready[f.id].available_on) if f.id in ready else None
        # NFR-33: an open window that passed without a confirmation needs an update.
        d["needs_update"] = f.status == "PUBLISHED" and f.id not in ready and f.start_on < clock.today() and (f.id not in pools or pools[f.id].phase != "FINAL")
        out.append(d)
    return await add_labels(a.db, out)


forecasts = Resource(router, "/forecasts", Forecast, "forecasts", ("API-HVT-001", "API-HVT-003", "API-HVT-007"),
                     lambda a: None if a.is_staff else or_(Forecast.season_id.in_(my_season_ids(a.org_id)), Forecast.status.in_(("PUBLISHED", "SUPERSEDED"))),
                     forecast_view, search=(Forecast.doc_no, Forecast.source), filters=("status", "season_id"), sort=("start_on", "end_on", "estimate", "revision"))


class ForecastTerms(Measured):
    QUANTITIES = ("estimate",)

    start_on: date
    end_on: date
    estimate: Qty0
    reserve_rate: Rate01 = Decimal("0.10")
    source: str = Field(default="FARMER", min_length=2, max_length=80)
    method_notes: Optional[str] = Field(default=None, max_length=2000)


class ForecastNew(ForecastTerms):
    season_id: uuid.UUID


class ForecastEdit(Measured, Edit):
    QUANTITIES = ("estimate",)

    start_on: Optional[date] = None
    end_on: Optional[date] = None
    estimate: Optional[Qty0] = None
    reserve_rate: Optional[Rate01] = None
    source: Optional[str] = Field(default=None, min_length=2, max_length=80)
    method_notes: Optional[str] = Field(default=None, max_length=2000)


def _window(start: date, end: date) -> None:
    if end < start:
        raise invalid("INVALID_WINDOW", "The window must end on or after its start", "ថ្ងៃបញ្ចប់ត្រូវនៅក្រោយថ្ងៃចាប់ផ្តើម")


async def live_season(a: Act, id: uuid.UUID) -> Season:
    season = await seasons.lock(a, id)
    await season_authority(a, season)
    if season.status == "CLOSED":
        raise conflict("INVALID_STATE", "The season is closed", "រដូវនេះបានបិទហើយ")
    return season


async def _next_revision(a: Act, season_id: uuid.UUID) -> int:
    return ((await a.db.execute(select(func.max(Forecast.revision)).where(Forecast.season_id == season_id))).scalar() or 0) + 1


@router.post("/forecasts", status_code=201, tags=["forecasts"])
async def create_forecast(body: ForecastNew, a: Act = allow("forecasts", "create")):
    """API-HVT-002"""
    season = await live_season(a, body.season_id)
    _window(body.start_on, body.end_on)
    if body.start_on < season.planted_on:
        raise invalid("INVALID_WINDOW", "The harvest cannot start before planting", "ការប្រមូលផលមិនអាចចាប់ផ្តើមមុនថ្ងៃដាំ")
    if (await a.db.execute(select(Forecast.id).where(Forecast.season_id == season.id, Forecast.status == "DRAFT"))).first():
        raise conflict("DUPLICATE_FORECAST", "This season already has a draft forecast", "រដូវនេះមានសេចក្តីព្រាងព្យាករណ៍រួចហើយ")
    f = Forecast(doc_no=await next_doc_no(a.db, "FCT"), status="DRAFT", revision=await _next_revision(a, season.id), created_by=a.cu.id, **body.model_dump())
    a.db.add(f)
    return await forecasts.done(a, f, "CREATE")


@router.patch("/forecasts/{id}", tags=["forecasts"])
async def edit_forecast(id: uuid.UUID, body: ForecastEdit, a: Act = allow("forecasts", "update")):
    """API-HVT-004"""
    f = await forecasts.lock(a, id)
    await live_season(a, f.season_id)
    if f.status != "DRAFT":
        raise conflict("INVALID_STATE", "Revise a published forecast instead of editing it", "សូមកែសម្រួលព្យាករណ៍ដែលបានផ្សព្វផ្សាយជំនួសវិញ")
    if any(v is None for k, v in body.model_dump(exclude_unset=True).items() if k != "method_notes"):
        raise invalid("VALUE_REQUIRED", "Fields cannot be empty")
    patch(f, body)
    _window(f.start_on, f.end_on)
    return await forecasts.done(a, f, "UPDATE")


async def _publish(a: Act, f: Forecast, season: Season) -> list[Shortfall]:
    """Confirm, supersede the prior revision and move the shared ceiling in one transaction."""
    if f.end_on < clock.today():
        raise invalid("INVALID_WINDOW", "The harvest window has already passed", "ពេលប្រមូលផលបានកន្លងផុតហើយ")
    prior = (await a.db.execute(select(Forecast).where(Forecast.season_id == season.id, Forecast.status == "PUBLISHED", Forecast.id != f.id).with_for_update())).scalar_one_or_none()
    pool_id = (await a.db.execute(select(SupplyPool.id).where(SupplyPool.season_id == season.id))).scalar_one_or_none()
    f.status, f.confirmed_at, f.prior_id = "PUBLISHED", clock.now(), prior.id if prior else f.prior_id
    if prior is not None:
        prior.status = "SUPERSEDED"
        await a.audit("SUPERSEDE", prior)
    cap = ceiling(f.estimate, f.reserve_rate)
    if pool_id is None:
        pool = SupplyPool(code=await next_doc_no(a.db, "SP"), season_id=season.id, forecast_id=f.id, cap=cap, created_by=a.cu.id)
        a.db.add(pool)
        await a.db.flush()
        created = await reassess(a.db, pool)
    else:
        pool = await lock_pool(a.db, pool_id)
        if pool.phase == "FINAL":
            raise conflict("HARVEST_FINAL", "The harvest is measured. The forecast can no longer change.", "ទិន្នផលបានវាស់រួចហើយ។ ព្យាករណ៍មិនអាចប្តូរបានទេ។")
        pool.forecast_id, pool.cap, pool.revision = f.id, cap, pool.revision + 1
        created = await reassess(a.db, pool)
    await a.audit("CAPACITY", pool, cap=cap, frozen=pool.frozen)
    farm = await a.find(Farm, season.farm_id)
    if prior is not None:
        # Readiness belongs to the revision it was given for.
        for r in (await current_readiness(a.db, [prior.id])).values():
            r.withdrawn_at, r.withdraw_reason = clock.now(), "Forecast revised"
            await alerts.retire(a.db, ("HARVEST_READY",), r)
        await watch.announce_revision(a.db, pool, season, farm, prior, f)
    else:
        await watch.schedule_planning(a.db, pool, season, farm, f)
    return created


@router.post("/forecasts/{id}/publish", tags=["forecasts"])
async def publish_forecast(id: uuid.UUID, body: Empty, a: Act = allow("forecasts", "manage")):
    """API-HVT-005 / FR-025: the grower's or mandated agent's own confirmation."""
    a.trader()
    f = await forecasts.visible(a, id)
    season = await live_season(a, f.season_id)
    f = await forecasts.lock(a, id)
    assert_transition(FORECAST_TRANSITIONS, f.status, "PUBLISHED", "Forecast")
    created = await _publish(a, f, season)
    return await forecasts.done(a, f, "PUBLISH", extra={"shortfalls": [s.doc_no for s in created]})


@router.post("/forecasts/{id}/revise", tags=["forecasts"])
async def revise_forecast(id: uuid.UUID, body: ForecastTerms, a: Act = allow("forecasts", "manage")):
    """API-HVT-006 / FR-026 / FR-034: adds the next revision; the earlier one is kept as superseded."""
    a.trader()
    old = await forecasts.visible(a, id)
    season = await live_season(a, old.season_id)
    old = await forecasts.lock(a, id)
    assert_transition(FORECAST_TRANSITIONS, old.status, "SUPERSEDED", "Forecast")
    _window(body.start_on, body.end_on)
    f = Forecast(doc_no=await next_doc_no(a.db, "FCT"), status="DRAFT", season_id=season.id, revision=await _next_revision(a, season.id), prior_id=old.id, created_by=a.cu.id, **body.model_dump())
    a.db.add(f)
    await a.db.flush()
    created = await _publish(a, f, season)
    return await forecasts.done(a, f, "REVISE", extra={"shortfalls": [s.doc_no for s in created]}, prior=old.doc_no)


@router.get("/forecasts/{id}/bulletin", tags=["forecasts"])
async def harvest_bulletin(id: uuid.UUID, a: Act = allow("forecasts", "view")):
    """Appendix K harvest bulletin (PDF). It states an expectation, shows the public area only and names no grower."""
    f = await forecasts.visible(a, id)
    if f.status != "PUBLISHED":
        raise conflict("INVALID_STATE", "Only the current published forecast has a bulletin", "មានតែព្យាករណ៍បច្ចុប្បន្នដែលបានផ្សព្វផ្សាយទេដែលមានព្រឹត្តិបត្រ")
    season = await a.find(Season, f.season_id)
    crop, farm = await a.find(Crop, season.crop_id), await a.find(Farm, season.farm_id)
    ready = (await current_readiness(a.db, [f.id])).get(f.id)
    s = await get_system_settings(a.db)
    site = get_settings().PUBLIC_APP_URL.rstrip("/")
    revised = f.confirmed_at.astimezone(clock.LOCAL_TZ).strftime("%d %b %Y %H:%M")
    pdf = render_document_pdf(
        title="HARVEST BULLETIN", subtitle=f.doc_no, org_name=s.org_name_en, org_info=s.address,
        meta_lines=[("Province", farm.province), ("Last revision", f"{f.revision}, {revised} (Phnom Penh)"), ("Ready", f"Yes, from {ready.available_on}" if ready else "Not yet confirmed by the farmer"),
                    ("To buy or ask", f"{site}/hvt/forecasts?open={f.id}" if site else f"Sign in to the marketplace and open forecast {f.doc_no}")],
        headers=["Crop", "Variety", "Harvest from", "Harvest to", "Expected (kg)"],
        rows=[[f"{crop.name_en} / {crop.name_km}", crop.variety, str(f.start_on), str(f.end_on), jsonable(f.estimate)]], totals=[],
        footer_note="A forecast is the farmer's expectation, not a promise. Reserve quantity in the marketplace to secure it.",
    )
    return Response(bytes(pdf), media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{f.doc_no}.pdf"', "Cache-Control": "private, no-store"})


# ================================================================ supply pools
async def pool_view(a: Act, rows: Sequence[SupplyPool]) -> list[dict[str, Any]]:
    """Other parties see what they can buy, not who holds the rest."""
    mine = await _mine(a)
    stock = await capacity.physical_free_of(a.db, rows)
    out = []
    for p in rows:
        d = serialize(p) if a.is_staff or p.season_id in mine else {k: v for k, v in serialize(p).items() if k in ("id", "code", "season_id", "forecast_id", "phase", "revision", "frozen")}
        d["available"] = jsonable(Decimal(0) if p.frozen else p.available)
        if a.is_staff or p.season_id in mine:
            d["at_risk"] = jsonable(p.at_risk)
            d["physical_free"] = jsonable(stock[p.id])
        out.append(d)
    return await add_labels(a.db, out)


def traded_pool_ids():
    return select(Listing.pool_id).where(Listing.status == "PUBLISHED")


pools = Resource(router, "/supply-pools", SupplyPool, "forecasts", ("API-HVT-008", "API-HVT-010", "API-HVT-014"),
                 lambda a: None if a.is_staff else or_(SupplyPool.season_id.in_(my_season_ids(a.org_id)), SupplyPool.id.in_(traded_pool_ids())), pool_view,
                 search=(SupplyPool.code,), filters=("season_id", "phase", "frozen"), sort=("cap", "code"))


class PoolNew(Body):
    forecast_id: uuid.UUID


class PoolEdit(Edit):
    blocked: Qty0


class Calculate(Body):
    final: bool = False
    final_net_yield: Optional[Qty0] = None


class Freeze(Body):
    frozen: bool = True
    reason: Optional[str] = Field(default=None, max_length=200)


async def _own_pool(a: Act, id: uuid.UUID) -> SupplyPool:
    p = await pools.visible(a, id)
    await season_authority(a, await a.find(Season, p.season_id))
    return await lock_pool(a.db, p.id)


@router.post("/supply-pools", status_code=201, tags=["supply-pools"])
async def create_pool(body: PoolNew, a: Act = allow("forecasts", "create")):
    """API-HVT-009: publishing a forecast already creates its pool, so this only fills a missing one."""
    f = await forecasts.visible(a, body.forecast_id)
    season = await live_season(a, f.season_id)
    if (await a.db.execute(select(SupplyPool.id).where(SupplyPool.season_id == season.id))).first():
        raise conflict("DUPLICATE_POOL", "This season already has a shared pool", "រដូវនេះមានអាងផ្គត់ផ្គង់រួមរួចហើយ")
    if f.status != "PUBLISHED":
        raise conflict("INVALID_STATE", "Publish the forecast first", "សូមផ្សព្វផ្សាយព្យាករណ៍ជាមុន")
    p = SupplyPool(code=await next_doc_no(a.db, "SP"), season_id=season.id, forecast_id=f.id, cap=ceiling(f.estimate, f.reserve_rate), created_by=a.cu.id)
    a.db.add(p)
    return await pools.done(a, p, "CREATE")


@router.patch("/supply-pools/{id}", tags=["supply-pools"])
async def edit_pool(id: uuid.UUID, body: PoolEdit, a: Act = allow("forecasts", "update")):
    """API-HVT-011: only the quantity the grower keeps back is editable; claims are system-controlled."""
    p = await _own_pool(a, id)
    patch(p, body)
    await reassess(a.db, p)
    return await pools.done(a, p, "UPDATE", blocked=p.blocked)


@router.post("/supply-pools/{id}/calculate", tags=["supply-pools"])
async def calculate_pool(id: uuid.UUID, body: Calculate, a: Act = allow("forecasts", "manage")):
    """API-HVT-012 / FR-027 / FR-033: with `final`, measured supply replaces the forecast ceiling. The two are never added."""
    p = await _own_pool(a, id)
    if body.final and p.phase != "FINAL":
        measured = Decimal(str((await a.db.execute(select(func.coalesce(func.sum(Lot.usable), 0)).where(Lot.pool_id == p.id))).scalar()))
        if measured > 0 and body.final_net_yield is not None and body.final_net_yield != measured:
            raise invalid("MASS_IMBALANCE", f"Measured lots total {jsonable(measured)}", f"ទម្ងន់ឡូតិ៍សរុប {jsonable(measured)}", {"measured": jsonable(measured)})
        total = measured if measured > 0 else body.final_net_yield
        if total is None:
            raise invalid("FINAL_YIELD_REQUIRED", "Register lots or enter the final net yield", "សូមចុះឈ្មោះឡូតិ៍ ឬបញ្ចូលទិន្នផលសុទ្ធចុងក្រោយ")
        p.phase, p.cap, p.revision = "FINAL", total, p.revision + 1
        season = await a.lock(Season, p.season_id)
        if season.status == "OPEN":
            season.status = "HARVESTING"
            await a.audit("HARVEST", season)
    elif p.phase == "FORECAST":
        f = await a.find(Forecast, p.forecast_id)
        p.cap = ceiling(f.estimate, f.reserve_rate)
    created = await reassess(a.db, p)
    return await pools.done(a, p, "CALCULATE", cap=p.cap, phase=p.phase, extra={"shortfalls": [s.doc_no for s in created]})


@router.post("/supply-pools/{id}/freeze", tags=["supply-pools"])
async def freeze_pool(id: uuid.UUID, body: Freeze, a: Act = allow("forecasts", "manage")):
    """API-HVT-013 / FR-028"""
    p = await _own_pool(a, id)
    if p.frozen == body.frozen:
        raise conflict("INVALID_STATE", "The pool already has this state", "អាងនេះមានស្ថានភាពនេះរួចហើយ")
    if not body.frozen and (p.freeze_reason == "RECONCILIATION" or p.held + p.committed + p.consumed + p.blocked > p.cap):
        raise conflict("CAPACITY_CHANGED", "Promises exceed the ceiling. Resolve the shortfall first.", "ការសន្យាលើសសមត្ថភាព។ សូមដោះស្រាយកង្វះខាតជាមុន។", {"at_risk": jsonable(p.at_risk)})
    p.frozen, p.freeze_reason = body.frozen, (body.reason or "MANUAL") if body.frozen else None
    return await pools.done(a, p, "FREEZE" if body.frozen else "UNFREEZE", reason=body.reason)


# ================================================================ shortfalls
def _my_orders(a: Act):
    return select(Order.id).where(or_(Order.buyer_id == a.org_id, Order.seller_id == a.org_id))


async def shortfall_view(a: Act, rows: Sequence[Shortfall]) -> list[dict[str, Any]]:
    orders = {o.id: o for o in (await a.db.execute(select(Order).where(Order.id.in_([s.order_id for s in rows])))).scalars().all()} if rows else {}
    lines: dict[uuid.UUID, Decimal] = {}
    if rows:
        for oid, q in (await a.db.execute(
            select(OrderLine.order_id, func.sum(OrderLine.qty)).join(Reservation, Reservation.id == OrderLine.reservation_id)
            .where(OrderLine.order_id.in_(orders), OrderLine.state == "CURRENT", Reservation.pool_id.in_([s.pool_id for s in rows])).group_by(OrderLine.order_id))).all():
            lines[oid] = q
    out = []
    for s in rows:
        o = orders[s.order_id]
        out.append({**serialize(s), "promised": jsonable(lines.get(s.order_id)), "my_side": "BUYER" if o.buyer_id == a.org_id else "SELLER" if o.seller_id == a.org_id else None})
    return await add_labels(a.db, out)


shortfalls = Resource(router, "/shortfalls", Shortfall, "forecasts", ("API-HVT-015", "API-HVT-016", "API-HVT-019"),
                      lambda a: None if a.is_staff else Shortfall.order_id.in_(_my_orders(a)), shortfall_view,
                      search=(Shortfall.doc_no,), filters=("status", "pool_id", "order_id"), sort=("due_at", "deficit"))


class Proposal(Body):
    quantity: Qty
    deliver_from: Optional[date] = None
    deliver_to: Optional[date] = None
    note: Optional[str] = Field(default=None, max_length=1000)


class ShortfallOpen(Body):
    pool_id: uuid.UUID
    order_id: uuid.UUID
    deficit: Optional[Qty] = None


class ShortfallResolve(Body):
    """PROPOSE (seller) -> ACCEPT or DISPUTE (buyer) -> WITHDRAW (seller drops the change)."""

    action: str = Field(pattern="^(PROPOSE|ACCEPT|DISPUTE|WITHDRAW)$")
    proposal: Optional[Proposal] = None
    note: Optional[str] = Field(default=None, max_length=1000)


@router.post("/shortfalls/open", tags=["shortfalls"])
async def open_shortfall(body: ShortfallOpen, a: Act = allow("forecasts", "manage")):
    """API-HVT-018 / FR-029: a review only. The promised quantity does not change."""
    p = await _own_pool(a, body.pool_id)
    order = await a.lock(Order, body.order_id, Order.status.in_(COMMITTED_ORDER_STATES))
    if not any(o.id == order.id for o, _ in await capacity.pool_orders(a.db, p.id)):
        raise conflict("INVALID_STATE", "This order does not use the pool", "ការបញ្ជាទិញនេះមិនប្រើអាងនេះទេ")
    if (await a.db.execute(select(Shortfall.id).where(Shortfall.order_id == order.id, Shortfall.pool_id == p.id, Shortfall.status != "RESOLVED"))).first():
        raise conflict("DUPLICATE_SHORTFALL", "A review is already open for this order", "មានការពិនិត្យរួចហើយសម្រាប់ការបញ្ជាទិញនេះ")
    deficit = body.deficit or p.at_risk
    if deficit <= 0:
        raise conflict("INVALID_STATE", "The pool covers every promise", "អាងនេះគ្របដណ្តប់គ្រប់ការសន្យា")
    s = await capacity.open_shortfall(a.db, p, order, deficit)
    return await shortfalls.done(a, s, "OPEN", deficit=deficit)


@router.post("/shortfalls/{id}/resolve", tags=["shortfalls"])
async def resolve_shortfall(id: uuid.UUID, body: ShortfallResolve, a: Act = allow("forecasts", "manage")):
    """API-HVT-017 / FR-030: only the buyer's acceptance changes the accepted quantity or dates."""
    from app.services.order_service import amend_line, release_shortfall_freeze

    s = await shortfalls.visible(a, id)
    pool = await lock_pool(a.db, s.pool_id)
    order = await a.lock(Order, s.order_id)
    s = await shortfalls.lock(a, id)
    if body.action == "PROPOSE":
        a.party(order.seller_id, message="Only the seller proposes a change")
        assert_transition(SHORTFALL_TRANSITIONS, s.status, "PROPOSED", "Shortfall")
        if body.proposal is None:
            raise invalid("PROPOSAL_REQUIRED", "Enter the proposed quantity", "សូមបញ្ចូលបរិមាណដែលស្នើ")
        if body.proposal.deliver_from and body.proposal.deliver_to:
            _window(body.proposal.deliver_from, body.proposal.deliver_to)
        s.status, s.proposal = "PROPOSED", jsonable(body.proposal.model_dump(exclude_none=True))
        other = order.buyer_id
    elif body.action in ("ACCEPT", "DISPUTE"):
        a.party(order.buyer_id, message="Only the buyer accepts or refuses the change")
        target = "RESOLVED" if body.action == "ACCEPT" else "DISPUTED"
        if s.status != "PROPOSED":
            assert_transition({"PROPOSED": SHORTFALL_TRANSITIONS["PROPOSED"]}, s.status, target, "Shortfall")
        s.status, s.decision = target, "ACCEPTED" if body.action == "ACCEPT" else "REFUSED"
        if body.action == "ACCEPT":
            line = next(ln for o, ln in await capacity.pool_orders(a.db, pool.id) if o.id == order.id)
            window = {k: s.proposal[k] for k in ("deliver_from", "deliver_to") if k in s.proposal}
            new = await amend_line(a, pool, order, line, Decimal(s.proposal["quantity"]), f"Shortfall {s.doc_no}", window, proposed_by=order.seller_id)
            s.resolution_ref = str(new.id)
            await agreement_service.follow_order_change(a, order, f"Shortfall {s.doc_no}", order.seller_id)
            await a.db.flush()
            await release_shortfall_freeze(a.db, pool)
        other = order.seller_id
    else:
        a.party(order.seller_id, message="Only the seller withdraws the change")
        if s.status not in ("PROPOSED", "DISPUTED"):
            assert_transition(SHORTFALL_TRANSITIONS, s.status, "RESOLVED", "Shortfall")
        if pool.at_risk > 0:
            raise conflict("CAPACITY_CHANGED", "The promise is still not covered", "ការសន្យានៅមិនទាន់គ្របដណ្តប់ទេ", {"at_risk": jsonable(pool.at_risk)})
        s.status, s.decision = "RESOLVED", "ORIGINAL_KEPT"
        other = order.buyer_id
    await alerts.queue(a.db, await alerts.members(a.db, other), kind="SHORTFALL", title=f"{order.doc_no}: shortfall {s.status.lower()}", message=body.note or "", href=f"/hvt/shortfalls?open={s.id}", entity=s)
    return await shortfalls.done(a, s, body.action, reason=body.note, decision=s.decision)


# ================================================================ readiness
async def readiness_view(a: Act, rows: Sequence[Readiness]) -> list[dict[str, Any]]:
    own = {f for f in (await a.db.execute(select(Forecast.id).where(Forecast.season_id.in_(my_season_ids(a.org_id))))).scalars().all()}
    out = []
    for r in rows:
        d = serialize(r, () if a.is_staff or r.forecast_id in own else ("evidence_ref", "confirmed_by", "created_by", "updated_by"))
        d["state"] = "WITHDRAWN" if r.withdrawn_at else "CONFIRMED" if r.confirmed_at else "PENDING"
        out.append(d)
    return await add_labels(a.db, out)


readiness = Resource(router, "/readiness", Readiness, "forecasts", ("API-HVT-020", "API-HVT-022", "API-HVT-026"),
                     lambda a: None if a.is_staff else or_(Readiness.forecast_id.in_(select(Forecast.id).where(Forecast.season_id.in_(my_season_ids(a.org_id)))), Readiness.confirmed_at.is_not(None)),
                     readiness_view, filters=("forecast_id",), sort=("available_on", "confirmed_at"))


class ReadinessNew(Body):
    forecast_id: uuid.UUID
    available_on: date
    evidence_ref: Optional[str] = Field(default=None, max_length=255)


class ReadinessEdit(Edit):
    available_on: Optional[date] = None
    evidence_ref: Optional[str] = Field(default=None, max_length=255)


class Withdraw(Body):
    reason: Reason


async def _own_readiness(a: Act, id: uuid.UUID) -> tuple[Readiness, Forecast, Season]:
    r = await readiness.visible(a, id)
    f = await a.find(Forecast, r.forecast_id)
    season = await live_season(a, f.season_id)
    return await readiness.lock(a, id), f, season


@router.post("/readiness", status_code=201, tags=["readiness"])
async def create_readiness(body: ReadinessNew, a: Act = allow("forecasts", "create")):
    """API-HVT-021: a draft. Nothing is announced until the grower confirms."""
    f = await forecasts.visible(a, body.forecast_id)
    await live_season(a, f.season_id)
    if f.status != "PUBLISHED":
        raise conflict("INVALID_STATE", "Readiness needs the current published forecast", "ត្រូវការព្យាករណ៍ដែលកំពុងផ្សព្វផ្សាយ")
    if (await a.db.execute(select(Readiness.id).where(Readiness.forecast_id == f.id, Readiness.withdrawn_at.is_(None)))).first():
        raise conflict("DUPLICATE_READINESS", "This forecast already has a readiness record", "ព្យាករណ៍នេះមានកំណត់ត្រាភាពរួចរាល់រួចហើយ")
    r = Readiness(**body.model_dump(), created_by=a.cu.id)
    a.db.add(r)
    return await readiness.done(a, r, "CREATE")


@router.patch("/readiness/{id}", tags=["readiness"])
async def edit_readiness(id: uuid.UUID, body: ReadinessEdit, a: Act = allow("forecasts", "update")):
    """API-HVT-023"""
    r, _, _ = await _own_readiness(a, id)
    if r.confirmed_at or r.withdrawn_at:
        raise conflict("INVALID_STATE", "Withdraw a confirmed readiness before changing it", "សូមដកភាពរួចរាល់មុនពេលកែប្រែ")
    patch(r, body)
    if r.available_on is None:
        raise invalid("VALUE_REQUIRED", "Enter the available date")
    return await readiness.done(a, r, "UPDATE")


@router.post("/readiness/{id}/confirm", tags=["readiness"])
async def confirm_readiness(id: uuid.UUID, body: Empty, a: Act = allow("forecasts", "manage")):
    """API-HVT-024 / FR-031: the only way a harvest becomes ready."""
    a.trader()
    r, f, season = await _own_readiness(a, id)
    if r.confirmed_at or r.withdrawn_at or f.status != "PUBLISHED":
        raise conflict("INVALID_STATE", "This readiness record can no longer be confirmed", "កំណត់ត្រានេះមិនអាចបញ្ជាក់បានទៀតទេ")
    r.confirmed_at, r.confirmed_by = clock.now(), a.cu.id
    if season.status == "OPEN":
        assert_transition(SEASON_TRANSITIONS, season.status, "HARVESTING", "Season")
        season.status = "HARVESTING"
        await a.audit("HARVEST", season)
    await a.db.flush()
    pool = (await a.db.execute(select(SupplyPool).where(SupplyPool.season_id == season.id))).scalar_one()
    await watch.announce_readiness(a.db, pool, r, True)
    return await readiness.done(a, r, "CONFIRM")


@router.post("/readiness/{id}/withdraw", tags=["readiness"])
async def withdraw_readiness(id: uuid.UUID, body: Withdraw, a: Act = allow("forecasts", "manage")):
    """API-HVT-025 / FR-032"""
    r, _, season = await _own_readiness(a, id)
    if r.withdrawn_at or not r.confirmed_at:
        raise conflict("INVALID_STATE", "Only a confirmed readiness can be withdrawn", "អាចដកបានតែភាពរួចរាល់ដែលបានបញ្ជាក់")
    r.withdrawn_at, r.withdraw_reason = clock.now(), body.reason
    await a.db.flush()
    pool = (await a.db.execute(select(SupplyPool).where(SupplyPool.season_id == season.id))).scalar_one()
    await watch.announce_readiness(a.db, pool, r, False, body.reason)
    return await readiness.done(a, r, "WITHDRAW", reason=body.reason)


__all__ = ["router", "live_season", "forecasts", "pools", "current_readiness", "farms"]
