"""Order lifecycle shared by checkout, shortfall acceptance and amendments."""
from datetime import date
from decimal import Decimal
from typing import Any, Optional
import uuid

from sqlalchemy import select

from app.core import clock
from app.core.act import Act
from app.core.exceptions import conflict
from app.models.access import Organization
from app.models.farming import Crop, Farm, Season
from app.models.harvest import Forecast, Shortfall, SupplyPool
from app.models.kf_base import ZERO
from app.models.market import Listing
from app.models.trade import ORDER_TRANSITIONS, Allocation, Order, OrderLine, Reservation
from app.services import alerts, capacity
from app.services.capacity import capacity_changed, hold_expired, line_total, lock_pool, reassess
from app.services.common import assert_transition
from app.services.fx import current_rate
from app.services.resource import jsonable, next_doc_no


async def _snapshot(a: Act, r: Reservation, listing: Listing, pool: SupplyPool) -> dict[str, Any]:
    """Frozen terms and specifications: later catalogue or price changes never reach the order (FR-018, FR-063)."""
    season = await a.find(Season, pool.season_id)
    crop = await a.find(Crop, season.crop_id)
    farm = await a.find(Farm, season.farm_id)
    fc = await a.find(Forecast, pool.forecast_id)
    return jsonable({
        "listing_no": listing.doc_no, "listing_revision": listing.revision, "headline": listing.headline, "mode": listing.mode, "terms": listing.terms,
        "crop": {"id": crop.id, "name_en": crop.name_en, "name_km": crop.name_km, "variety": crop.variety, "base_unit": crop.base_unit},
        "grade": listing.grade, "grade_label": crop.grade_scheme.get(listing.grade), "grade_scheme": crop.grade_scheme,
        "farm": farm.display_name, "public_area": farm.public_area, "season": season.doc_no,
        "forecast": {"no": fc.doc_no, "revision": fc.revision}, "deliver_from": fc.start_on, "deliver_to": fc.end_on,
        "source": {"kind": r.source_kind, "ref": r.source_ref, "revision": r.source_revision},
    })


async def convert_hold(a: Act, pool: SupplyPool, r: Reservation, order: Order, listing: Listing) -> OrderLine:
    """Move the quantity from held to committed. The caller holds the pool lock."""
    if r.status == "EXPIRED":
        raise hold_expired()
    if r.status == "HELD":  # ordering confirms the hold
        r.status = "CONFIRMED"
        await a.audit("CONFIRM", r)
    if r.status != "CONFIRMED":
        raise conflict("INVALID_STATE", f"The hold is {r.status.lower()}", "ការកក់ទុកនេះមិនអាចប្រើបានទេ", {"current": r.status})
    if pool.frozen:
        raise capacity_changed(pool, ZERO)
    r.status = "CONVERTED"
    pool.held -= r.quantity
    pool.committed += r.quantity
    line = OrderLine(order_id=order.id, reservation_id=r.id, listing_id=listing.id, qty=r.quantity, unit="kg", unit_price=r.unit_price,
                     amount=line_total(r.quantity, r.unit_price, r.currency), grade=listing.grade, snapshot=await _snapshot(a, r, listing, pool), created_by=a.cu.id)
    a.db.add(line)
    await a.audit("CONVERT", r, order=order.doc_no)
    return line


async def place_order(a: Act, reservation_id: uuid.UUID) -> tuple[Order, bool]:
    """FR-063: one order per hold. Returns (order, created)."""
    r = await a.find(Reservation, reservation_id, Reservation.buyer_id == a.require_org())
    pool = await lock_pool(a.db, r.pool_id)
    r = await a.lock(Reservation, r.id)
    if r.status == "CONVERTED":
        line = (await a.db.execute(select(OrderLine).where(OrderLine.reservation_id == r.id, OrderLine.revision == 1))).scalar_one()
        return await a.find(Order, line.order_id), False
    a.trader()
    listing = await a.find(Listing, r.listing_id)
    await capacity.check_mandate(a.db, listing)  # TS-067: a lapsed mandate creates no new commitment
    buyer = await a.find(Organization, r.buyer_id)
    kind = "PERSONAL" if buyer.kind == "INDIVIDUAL" else listing.mode
    rate = await current_rate(a.db)
    order = Order(doc_no=await next_doc_no(a.db, "KF"), status="PLACED", reservation_id=r.id, buyer_id=r.buyer_id, seller_id=r.seller_id, kind=kind,
                  total=line_total(r.quantity, r.unit_price, r.currency), currency=r.currency, currency_rate=rate.rate if rate else None, placed_at=clock.now(), created_by=a.cu.id)
    a.db.add(order)
    await a.db.flush()
    await convert_hold(a, pool, r, order, listing)
    await a.audit("PLACE", order, total=order.total, currency=order.currency)
    await alerts.queue(a.db, await alerts.members(a.db, order.seller_id), kind="ORDER", title=f"New order {order.doc_no}", message=f"{jsonable(r.quantity)} kg of {listing.headline}", href=f"/res/orders?open={order.id}", entity=order)
    if kind == "PERSONAL" and listing.mode == "READY":  # SRS 8.3: published ready-stock terms are accepted at once
        await confirm_order(a, order)
    return order, True


async def confirm_order(a: Act, order: Order) -> None:
    assert_transition(ORDER_TRANSITIONS, order.status, "CONFIRMED", "Order")
    order.status = "CONFIRMED"
    await a.db.flush()
    lines = (await a.db.execute(select(OrderLine).where(OrderLine.order_id == order.id, OrderLine.state == "CURRENT"))).scalars().all()
    for ln in lines:
        a.db.add(pending_allocation(ln, ln.qty, a.cu.id))
    await a.audit("CONFIRM", order)


def pending_allocation(line: OrderLine, quantity: Decimal, actor: Optional[uuid.UUID]) -> Allocation:
    return Allocation(reservation_id=line.reservation_id, order_line_id=line.id, quantity=quantity, operation_key=uuid.uuid4().hex, created_by=actor)


async def recalculate(a: Act, order: Order) -> None:
    """LOC-04: the total is the sum of rounded lines."""
    await a.db.flush()
    rows = (await a.db.execute(select(OrderLine).where(OrderLine.order_id == order.id, OrderLine.state == "CURRENT"))).scalars().all()
    for ln in rows:
        ln.amount = line_total(ln.qty, ln.unit_price, order.currency)
    order.total = sum((ln.amount for ln in rows), ZERO)


async def line_allocations(a: Act, line: OrderLine) -> list[Allocation]:
    """Live allocations of a line, whichever amendment they were created for."""
    stmt = select(Allocation).where(Allocation.reservation_id == line.reservation_id, Allocation.released_at.is_(None)).order_by(Allocation.created_at)
    return list((await a.db.execute(stmt)).scalars().all())


async def amend_line(a: Act, pool: SupplyPool, order: Order, line: OrderLine, quantity: Decimal, reason: str, window: dict[str, str],
                     proposed_by: uuid.UUID, proposal: Optional[OrderLine] = None, unit_price: Optional[Decimal] = None) -> OrderLine:
    """FR-066: the accepted change becomes a new revision; the original row keeps its quantity. Needs the pool lock."""
    if order.status not in ("PLACED", "CONFIRMED"):
        raise conflict("INVALID_STATE", "This order can no longer be amended", "ការបញ្ជាទិញនេះមិនអាចកែប្រែបានទៀតទេ", {"current": order.status})
    delta = quantity - line.qty
    if delta > 0 and (pool.frozen or pool.available < delta):
        raise capacity_changed(pool, pool.available)
    live = await line_allocations(a, line)
    assigned = sum((x.quantity for x in live if x.lot_id), ZERO)
    if assigned > quantity:
        raise conflict("ALLOCATION_EXCEEDS", "Release assigned lots before reducing the quantity", "សូមដោះលែងឡូតិ៍មុនពេលកាត់បន្ថយបរិមាណ")
    if proposal is None:
        last = (await a.db.execute(select(OrderLine.revision).where(OrderLine.reservation_id == line.reservation_id).order_by(OrderLine.revision.desc()).limit(1))).scalar_one()
        price = unit_price or line.unit_price
        proposal = OrderLine(order_id=order.id, reservation_id=line.reservation_id, listing_id=line.listing_id, unit=line.unit, unit_price=price, grade=line.grade,
                             revision=last + 1, prior_id=line.id, proposed_by_org=proposed_by, reason=reason, qty=quantity, created_by=a.cu.id,
                             amount=line_total(quantity, price, order.currency), snapshot={**line.snapshot, **window})
        a.db.add(proposal)
    line.state, proposal.state = "SUPERSEDED", "CURRENT"
    pool.committed += delta
    await a.db.flush()
    if order.status == "CONFIRMED":
        for x in live:
            if x.lot_id is None:
                x.released_at = clock.now()
        if quantity > assigned:
            a.db.add(pending_allocation(proposal, quantity - assigned, a.cu.id))
        else:
            await mark_allocated(a, order)
    await recalculate(a, order)
    await a.audit("AMEND", order, reason=reason, quantity=quantity, prior_quantity=line.qty)
    return proposal


async def mark_allocated(a: Act, order: Order) -> bool:
    """CONFIRMED -> ALLOCATED once every line is fully covered by measured lots."""
    await a.db.flush()
    lines = (await a.db.execute(select(OrderLine).where(OrderLine.order_id == order.id, OrderLine.state == "CURRENT"))).scalars().all()
    for ln in lines:
        if sum((x.quantity for x in await line_allocations(a, ln) if x.lot_id), ZERO) != ln.qty:
            return False
    if order.status == "CONFIRMED":
        order.status = "ALLOCATED"
        await a.audit("ALLOCATE", order)
    return True


async def release_shortfall_freeze(db: Any, pool: SupplyPool) -> None:
    """Lift a capacity freeze after an accepted change when the promises fit again."""
    await reassess(db, pool)


async def cancel_order(a: Act, order_id: uuid.UUID, reason: str, evidence_ref: Optional[str], agreed: bool = False) -> Order:
    """FR-064: terms depend on the state. Caller has checked that the actor is a party.

    `agreed`: both parties confirmed the cancellation of an active agreement, and the deposit goes to a refund review.
    """
    res_ids = (await a.db.execute(select(OrderLine.reservation_id).where(OrderLine.order_id == order_id).distinct())).scalars().all()
    pool_ids = (await a.db.execute(select(Reservation.pool_id).where(Reservation.id.in_(res_ids)).distinct())).scalars().all()
    pools = await capacity.lock_pools(a.db, pool_ids)
    order = await a.lock(Order, order_id)
    assert_transition(ORDER_TRANSITIONS, order.status, "CANCELLED", "Order")
    if not agreed:
        from app.services.agreement_service import live_agreement

        g = await live_agreement(a.db, order.id, "ACTIVE")
        if g is not None:
            raise conflict("AGREEMENT_ACTIVE", f"Cancel agreement {g.doc_no} instead. Both parties must agree.", f"សូមបោះបង់កិច្ចសន្យា {g.doc_no} ជំនួសវិញ។ ភាគីទាំងពីរត្រូវយល់ព្រម។")
    if not agreed and order.advance_received > 0 and order.deposit_reviewed_by is None:
        raise conflict("DEPOSIT_REVIEW_REQUIRED", "Finance must review the paid deposit before cancellation", "ផ្នែកហិរញ្ញវត្ថុត្រូវពិនិត្យប្រាក់កក់មុនពេលបោះបង់")
    if order.status in ("CONFIRMED", "ALLOCATED") and not evidence_ref:
        raise conflict("EVIDENCE_REQUIRED", "A confirmed order needs a cancellation evidence reference", "ការបញ្ជាទិញដែលបានបញ្ជាក់ត្រូវការឯកសារយោងសម្រាប់ការបោះបង់")
    by_res = {r.id: r for r in (await a.db.execute(select(Reservation).where(Reservation.id.in_(res_ids)))).scalars().all()}
    for ln in (await a.db.execute(select(OrderLine).where(OrderLine.order_id == order.id, OrderLine.state == "CURRENT"))).scalars().all():
        pools[by_res[ln.reservation_id].pool_id].committed -= ln.qty
        for x in await line_allocations(a, ln):
            x.released_at = clock.now()
    order.status, order.cancel_reason, order.cancel_evidence_ref = "CANCELLED", reason, evidence_ref
    for s in (await a.db.execute(select(Shortfall).where(Shortfall.order_id == order.id, Shortfall.status != "RESOLVED"))).scalars().all():
        s.status, s.decision, s.resolution_ref = "RESOLVED", "ORDER_CANCELLED", order.doc_no
        await a.audit("CLOSE", s, reason=f"Order {order.doc_no} cancelled")
    await a.db.flush()
    for p in pools.values():
        await reassess(a.db, p)
    await alerts.queue(a.db, await alerts.members(a.db, order.buyer_id, order.seller_id), kind="ORDER", title=f"Order {order.doc_no} was cancelled", message=reason, href=f"/res/orders?open={order.id}", entity=order)
    return order


__all__ = ["place_order", "confirm_order", "amend_line", "cancel_order", "recalculate", "mark_allocated", "convert_hold", "date"]
