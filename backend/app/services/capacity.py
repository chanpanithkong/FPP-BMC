"""Shared capacity: the only code that changes supply_pools.held / committed / cap.

Fixed-price checkout, accepted negotiation and auction award all call `claim()` (SRS 8.3).
Pools are locked in ascending id order, due holds are expired, then balances are rechecked (SRS 10.4).
"""
from datetime import timedelta
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from typing import Iterable, Optional
import uuid

from sqlalchemy import func, or_, select, union, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.act import mandate_invalid, unavailable
from app.core.config import get_settings
from app.core.exceptions import AppException, conflict
from app.models.access import Organization
from app.models.farming import Farm, Mandate, Season
from app.models.harvest import Lot, Shortfall, SupplyPool
from app.models.kf_base import ZERO
from app.models.market import Listing
from app.models.trade import COMMITTED_ORDER_STATES, Allocation, Order, OrderLine, Reservation
from app.services import alerts
from app.services.resource import jsonable, next_doc_no

BASE = Decimal("0.000001")
CAPACITY_FREEZE = "CAPACITY"


def ceiling(estimate: Decimal, reserve_rate: Decimal) -> Decimal:
    """SRS 8.2: estimate x (1 - reserve), rounded down to the base precision."""
    return (estimate * (Decimal(1) - reserve_rate)).quantize(BASE, rounding=ROUND_DOWN)


def line_total(qty: Decimal, price: Decimal, currency: str) -> Decimal:
    """LOC-04: half-up, two places for USD and whole riel for KHR."""
    return (qty * price).quantize(Decimal("0.01") if currency == "USD" else Decimal("1"), rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------- locking
async def lock_pools(db: AsyncSession, ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, SupplyPool]:
    """Writing first takes the row lock on PostgreSQL and the write lock on SQLite."""
    await db.flush()
    ordered = sorted(set(ids))
    for pid in ordered:
        await db.execute(update(SupplyPool).where(SupplyPool.id == pid).values(seq=SupplyPool.seq + 1).execution_options(synchronize_session=False))
    rows = (await db.execute(select(SupplyPool).where(SupplyPool.id.in_(ordered)).execution_options(populate_existing=True))).scalars().all()
    pools = {p.id: p for p in rows}
    if len(pools) != len(ordered):
        raise unavailable()
    for p in rows:
        await _expire_holds(db, p)
    return pools


async def lock_pool(db: AsyncSession, pool_id: uuid.UUID) -> SupplyPool:
    return (await lock_pools(db, [pool_id]))[pool_id]


async def _expire_holds(db: AsyncSession, pool: SupplyPool) -> int:
    """FR-062: runs under the pool lock, so each hold is released exactly once."""
    due = (await db.execute(
        select(Reservation).where(Reservation.pool_id == pool.id, Reservation.status == "HELD", Reservation.expires_at <= clock.now())
        .execution_options(populate_existing=True)
    )).scalars().all()
    for r in due:
        r.status = "EXPIRED"
        r.released_at = clock.now()
        pool.held -= r.quantity
        await alerts.queue(db, await alerts.members(db, r.buyer_id), kind="HOLD_EXPIRED", title=f"Hold {r.doc_no} expired",
                           message="The quantity returned to availability. Request a new hold if you still need it.",
                           href=f"/res/reservations?open={r.id}", entity=r, key=f"hold-expired:{r.id}")
    await db.flush()
    return len(due)


# ---------------------------------------------------------------- mandates
def mandate_active(m: Mandate) -> bool:
    d = clock.today()
    return m.approved_at is not None and m.revoked_at is None and m.starts_on <= d <= m.ends_on


def active_mandate_filter() -> tuple:
    d = clock.today()
    return (Mandate.approved_at.is_not(None), Mandate.revoked_at.is_(None), Mandate.starts_on <= d, Mandate.ends_on >= d)


async def check_mandate(db: AsyncSession, listing: Listing, quantity: Decimal = ZERO) -> None:
    """FR-015 / FR-016: scope, dates and signed quantity are checked on every new commitment."""
    if listing.mandate_id is None:
        return
    m = (await db.execute(select(Mandate).where(Mandate.id == listing.mandate_id).execution_options(populate_existing=True))).scalar_one()
    if not mandate_active(m) or m.agent_id != listing.seller_id:
        raise mandate_invalid("The cooperative mandate is not active. Contact the farm owner.", "អាណត្តិសហគមន៍មិនមានសុពលភាពទេ។ សូមទាក់ទងម្ចាស់កសិដ្ឋាន។")
    if str(listing.crop_id) not in m.crop_scope:
        raise mandate_invalid("The mandate does not cover this crop", "អាណត្តិមិនគ្របដណ្តប់ដំណាំនេះទេ")
    limit = m.limits.get("max_quantity")
    if limit is not None:
        used = (await db.execute(
            select(func.coalesce(func.sum(Reservation.quantity), 0)).join(Listing, Listing.id == Reservation.listing_id)
            .outerjoin(Order, Order.reservation_id == Reservation.id)
            .where(Listing.mandate_id == m.id, Reservation.status.in_(("HELD", "CONFIRMED", "CONVERTED")), or_(Order.id.is_(None), Order.status != "CANCELLED"))
        )).scalar()
        if Decimal(str(used)) + quantity > Decimal(str(limit)):
            raise mandate_invalid(f"The signed mandate limit of {limit} would be exceeded", "លើសពីបរិមាណដែលបានចុះហត្ថលេខាក្នុងអាណត្តិ")


# ---------------------------------------------------------------- physical stock
async def physical_free_of(db: AsyncSession, pools: Iterable[SupplyPool]) -> dict[uuid.UUID, Decimal]:
    """Released lot weight that no promise needs, per pool. Forward commitments come first (FR-067)."""
    pools = list(pools)
    released = {p: w for p, w in (await db.execute(select(Lot.pool_id, func.sum(Lot.usable)).where(Lot.pool_id.in_([p.id for p in pools]), Lot.state == "RELEASED").group_by(Lot.pool_id))).all()} if pools else {}
    return {p.id: max(ZERO, Decimal(str(released.get(p.id, 0))) - p.held - p.committed - p.consumed - p.blocked) for p in pools}


async def physical_free(db: AsyncSession, pool: SupplyPool) -> Decimal:
    return (await physical_free_of(db, [pool]))[pool.id]


async def available_for(db: AsyncSession, listing: Listing, pool: SupplyPool) -> Decimal:
    if pool.frozen:
        return ZERO
    return min(pool.available, await physical_free(db, pool)) if listing.mode == "READY" else pool.available


async def lot_free(db: AsyncSession, lot: Lot) -> Decimal:
    used = (await db.execute(select(func.coalesce(func.sum(Allocation.quantity), 0)).where(Allocation.lot_id == lot.id, Allocation.released_at.is_(None)))).scalar()
    return lot.usable - Decimal(str(used))


# ---------------------------------------------------------------- claims
def capacity_changed(pool: SupplyPool, available: Decimal) -> AppException:
    return conflict("CAPACITY_CHANGED", "Not enough quantity is available. Reload and choose a smaller amount.",
                    "បរិមាណដែលនៅសល់មិនគ្រប់គ្រាន់ទេ។ សូមផ្ទុកឡើងវិញ ហើយជ្រើសរើសបរិមាណតិចជាងនេះ។",
                    {"available": jsonable(available), "revision": pool.revision})


def check_quantity(listing: Listing, quantity: Decimal) -> None:
    if quantity < listing.minimum:
        raise AppException(422, "QUANTITY_BELOW_MINIMUM", f"The minimum is {jsonable(listing.minimum)}", f"បរិមាណអប្បបរមាគឺ {jsonable(listing.minimum)}", {"minimum": jsonable(listing.minimum)})
    if (quantity - listing.minimum) % listing.step != 0:
        raise AppException(422, "QUANTITY_STEP_INVALID", f"Quantity must rise in steps of {jsonable(listing.step)}", f"បរិមាណត្រូវកើនតាមជំហាន {jsonable(listing.step)}", {"step": jsonable(listing.step)})


async def check_sellable(db: AsyncSession, listing: Listing, quantity: Decimal) -> None:
    if listing.status != "PUBLISHED" or listing.expires_at <= clock.now():
        raise conflict("LISTING_UNAVAILABLE", "This listing does not accept new orders", "ការលក់នេះមិនទទួលការបញ្ជាទិញថ្មីទេ")
    seller = (await db.execute(select(Organization).where(Organization.id == listing.seller_id))).scalar_one()
    if not seller.active:
        raise AppException(403, "ORGANIZATION_SUSPENDED", "The seller cannot start new trades", "អ្នកលក់មិនអាចចាប់ផ្តើមជំនួញថ្មីបានទេ")
    await check_mandate(db, listing, quantity)


async def claim(db: AsyncSession, *, listing: Listing, buyer_id: uuid.UUID, quantity: Decimal, unit_price: Decimal, operation_key: str,
                source_kind: str, source_ref: str, source_revision: int, actor: Optional[uuid.UUID]) -> Reservation:
    """Take quantity from the shared pool or raise 409 CAPACITY_CHANGED. One operation key yields one hold."""
    pool = await lock_pool(db, listing.pool_id)
    listing = (await db.execute(select(Listing).where(Listing.id == listing.id).with_for_update().execution_options(populate_existing=True))).scalar_one()

    prior = (await db.execute(select(Reservation).where(Reservation.buyer_id == buyer_id, Reservation.operation_key == operation_key))).scalar_one_or_none()
    if prior is not None:
        if prior.listing_id == listing.id and prior.quantity == quantity and prior.source_ref == source_ref:
            return prior
        raise conflict("IDEMPOTENCY_CONFLICT", "This operation key was used for a different claim", "លេខកូដប្រតិបត្តិការនេះត្រូវបានប្រើរួចហើយ")

    if listing.seller_id == buyer_id:
        raise conflict("SELF_TRADE", "A seller cannot buy from its own listing", "អ្នកលក់មិនអាចទិញពីការលក់របស់ខ្លួនបានទេ")
    check_quantity(listing, quantity)
    await check_sellable(db, listing, quantity)
    free = await available_for(db, listing, pool)
    if free < quantity:
        raise capacity_changed(pool, free)

    pool.held += quantity
    r = Reservation(
        doc_no=await next_doc_no(db, "RSV"), status="HELD", listing_id=listing.id, pool_id=pool.id, buyer_id=buyer_id, seller_id=listing.seller_id,
        quantity=quantity, expires_at=clock.now() + timedelta(minutes=get_settings().HOLD_MINUTES), operation_key=operation_key,
        source_kind=source_kind, source_ref=source_ref, source_revision=source_revision, unit_price=unit_price, currency=listing.currency, created_by=actor,
    )
    db.add(r)
    await db.flush()
    return r


def hold_expired() -> AppException:
    return AppException(410, "HOLD_EXPIRED", "This hold expired. Request a new one.", "ការកក់ទុកនេះបានផុតកំណត់។ សូមស្នើសុំថ្មី។")


async def release_hold(db: AsyncSession, r: Reservation, pool: SupplyPool) -> None:
    """Caller holds the pool lock and has validated the transition."""
    pool.held -= r.quantity
    r.status = "RELEASED"
    r.released_at = clock.now()


# ---------------------------------------------------------------- revisions and shortfalls
async def pool_orders(db: AsyncSession, pool_id: uuid.UUID) -> list[tuple[Order, OrderLine]]:
    stmt = (
        select(Order, OrderLine).join(OrderLine, OrderLine.order_id == Order.id).join(Reservation, Reservation.id == OrderLine.reservation_id)
        .where(Reservation.pool_id == pool_id, OrderLine.state == "CURRENT", Order.status.in_(COMMITTED_ORDER_STATES))
        .order_by(Order.placed_at.desc(), Order.id)
    )
    return [(o, ln) for o, ln in (await db.execute(stmt)).all()]


async def reassess(db: AsyncSession, pool: SupplyPool) -> list[Shortfall]:
    """FR-028 / FR-029: freeze sales when promises exceed the ceiling and open a review for the newest orders.

    Accepted quantities are never reduced here.
    """
    await db.flush()
    over = pool.held + pool.committed + pool.consumed + pool.blocked > pool.cap
    if over or pool.cap == 0:
        if not pool.frozen:
            pool.frozen, pool.freeze_reason = True, CAPACITY_FREEZE
    elif pool.frozen and pool.freeze_reason == CAPACITY_FREEZE:
        pool.frozen, pool.freeze_reason = False, None

    open_rows = (await db.execute(select(Shortfall).where(Shortfall.pool_id == pool.id, Shortfall.status != "RESOLVED"))).scalars().all()
    remaining = pool.at_risk - sum((s.deficit for s in open_rows), ZERO)
    reviewed = {s.order_id for s in open_rows}
    created: list[Shortfall] = []
    for order, line in await pool_orders(db, pool.id):
        if remaining <= 0:
            break
        if order.id in reviewed:
            continue
        share = min(remaining, line.qty)
        created.append(await open_shortfall(db, pool, order, share))
        remaining -= share
    return created


async def open_shortfall(db: AsyncSession, pool: SupplyPool, order: Order, deficit: Decimal, proposal: Optional[dict] = None) -> Shortfall:
    s = Shortfall(doc_no=await next_doc_no(db, "SHF"), status="OPEN", pool_id=pool.id, order_id=order.id, deficit=deficit, proposal=proposal or {},
                  due_at=clock.now() + timedelta(hours=get_settings().SHORTFALL_RESPONSE_HOURS))
    db.add(s)
    await db.flush()
    from app.services.agreement_service import link_shortfall

    await link_shortfall(db, s)
    await alerts.queue(db, await alerts.members(db, order.buyer_id, order.seller_id), kind="SHORTFALL", title=f"{order.doc_no}: {jsonable(deficit)} at risk",
                       message="The harvest revision does not cover the full promise. The accepted quantity stays until both parties agree a change.",
                       href=f"/hvt/shortfalls?open={s.id}", entity=s, key=f"shortfall:{s.id}")
    return s


async def drifted_pools(db: AsyncSession) -> list[uuid.UUID]:
    """Pools whose stored claims look different from their holds and orders. reconcile() decides under the lock."""
    held = select(Reservation.pool_id, func.sum(Reservation.quantity).label("qty")).where(Reservation.status.in_(("HELD", "CONFIRMED"))).group_by(Reservation.pool_id).subquery()
    sold = (select(Reservation.pool_id, func.sum(OrderLine.qty).label("qty")).join(OrderLine, OrderLine.reservation_id == Reservation.id).join(Order, Order.id == OrderLine.order_id)
            .where(OrderLine.state == "CURRENT", Order.status.in_(COMMITTED_ORDER_STATES)).group_by(Reservation.pool_id).subquery())
    stmt = (select(SupplyPool.id).outerjoin(held, held.c.pool_id == SupplyPool.id).outerjoin(sold, sold.c.pool_id == SupplyPool.id)
            .where(or_(SupplyPool.held != func.coalesce(held.c.qty, 0), SupplyPool.committed != func.coalesce(sold.c.qty, 0))).order_by(SupplyPool.id))
    return list((await db.execute(stmt)).scalars().all())


async def reconcile(db: AsyncSession, pool_id: uuid.UUID) -> Optional[dict[str, str]]:
    """SRS 10.3.1: rebuild claims from holds and orders; freeze the pool when they differ."""
    pool = await lock_pool(db, pool_id)
    held = Decimal(str((await db.execute(select(func.coalesce(func.sum(Reservation.quantity), 0)).where(Reservation.pool_id == pool.id, Reservation.status.in_(("HELD", "CONFIRMED"))))).scalar()))
    committed = sum((ln.qty for _, ln in await pool_orders(db, pool.id)), ZERO)
    if held == pool.held and committed == pool.committed:
        return None
    pool.frozen, pool.freeze_reason = True, "RECONCILIATION"
    return {"pool": pool.code, "held": f"{jsonable(pool.held)} / {jsonable(held)}", "committed": f"{jsonable(pool.committed)} / {jsonable(committed)}"}


# ---------------------------------------------------------------- visibility
def my_farm_ids(org_id: Optional[uuid.UUID]):
    """Farms the organization owns or sells for under an active mandate."""
    # Two index lookups. An OR across both would read every farm.
    mine = union(select(Farm.id).where(Farm.organization_id == org_id), select(Mandate.farm_id).where(Mandate.agent_id == org_id, *active_mandate_filter())).subquery()
    return select(mine.c.id)


def my_season_ids(org_id: Optional[uuid.UUID]):
    return select(Season.id).where(Season.farm_id.in_(my_farm_ids(org_id)))
