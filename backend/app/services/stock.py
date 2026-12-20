"""Physical stock: one signed ledger per lot (FR-083). Promises live in capacity.py."""
from decimal import Decimal
from typing import Any, Optional
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.exceptions import conflict
from app.models.contract import LotLink, Movement, Weighing
from app.models.harvest import Lot, SupplyPool
from app.models.kf_base import ZERO
from app.services import capacity
from app.services.resource import jsonable

FARM, TRANSIT, BUYER = "FARM", "TRANSIT", "BUYER"


async def balances(db: AsyncSession, lot_ids: list[uuid.UUID]) -> dict[uuid.UUID, dict[str, Decimal]]:
    """Weight on hand per lot and custody place."""
    await db.flush()
    out: dict[uuid.UUID, dict[str, Decimal]] = {i: {} for i in lot_ids}
    if lot_ids:
        stmt = select(Movement.lot_id, Movement.custody, func.sum(Movement.delta)).where(Movement.lot_id.in_(lot_ids)).group_by(Movement.lot_id, Movement.custody)
        for lot_id, place, q in (await db.execute(stmt)).all():
            if q:
                out[lot_id][place] = Decimal(str(q))
    return out


async def post(db: AsyncSession, lot: Lot, delta: Decimal, reason: str, custody: str, location: str, event_key: str, actor: Optional[uuid.UUID], note: Optional[str] = None,
               reversal_id: Optional[uuid.UUID] = None, at: Any = None) -> Movement:
    """Append one event. Replaying an event key returns the first posting and moves nothing (FR-084)."""
    seen = (await db.execute(select(Movement).where(Movement.event_key == event_key))).scalar_one_or_none()
    if seen is not None:
        if seen.lot_id != lot.id or seen.delta != delta or seen.reason != reason:
            raise conflict("IDEMPOTENCY_CONFLICT", "This event key was used for a different movement", "លេខកូដព្រឹត្តិការណ៍នេះត្រូវបានប្រើរួចហើយ")
        return seen
    here = (await balances(db, [lot.id]))[lot.id].get(custody, ZERO)
    if here + delta < 0:
        raise conflict("MASS_IMBALANCE", f"Only {jsonable(here)} kg is at this place", f"មានតែ {jsonable(here)} គ.ក្រ នៅទីនេះ", {"on_hand": jsonable(here)})
    m = Movement(lot_id=lot.id, delta=delta, reason=reason, custody=custody, location=location[:200], event_key=event_key, at_time=at or clock.now(), note=note, reversal_id=reversal_id, created_by=actor)
    db.add(m)
    await db.flush()
    return m


async def transfer(db: AsyncSession, lot: Lot, qty: Decimal, reason: str, src: str, dst: Optional[str], src_at: str, dst_at: str, key: str, actor: Optional[uuid.UUID], note: Optional[str] = None) -> None:
    """Custody change: the weight leaves one place and arrives at the other. Without `dst` it leaves the ledger."""
    await post(db, lot, -qty, reason, src, src_at, f"{key}:out", actor, note)
    if dst:
        await post(db, lot, qty, reason, dst, dst_at, f"{key}:in", actor, note)


async def current_reading(db: AsyncSession, lot_id: uuid.UUID) -> Optional[Weighing]:
    """The stock reading that nothing supersedes."""
    await db.flush()
    newer = select(Weighing.supersedes_id).where(Weighing.supersedes_id.is_not(None))
    return (await db.execute(select(Weighing).where(Weighing.lot_id == lot_id, Weighing.purpose == "STOCK", Weighing.id.not_in(newer)))).scalar_one_or_none()


async def resize(db: AsyncSession, pool: SupplyPool, lot: Lot, delta: Decimal) -> None:
    """Change usable weight after a correction or loss. Assigned weight is protected; a measured ceiling follows. Needs the pool lock."""
    free = await capacity.lot_free(db, lot)
    if free + delta < 0:
        raise conflict("ALLOCATION_EXCEEDS", f"Only {jsonable(free)} kg of this lot is unassigned", f"មានតែ {jsonable(free)} គ.ក្រ ដែលមិនទាន់បានកំណត់", {"free": jsonable(free)})
    lot.usable += delta
    if pool.phase == "FINAL":
        pool.cap = max(ZERO, pool.cap + delta)
        pool.revision += 1
        await capacity.reassess(db, pool)
    await db.flush()


async def family(db: AsyncSession, lot_id: uuid.UUID) -> tuple[list[uuid.UUID], list[LotLink]]:
    """The lot and its ancestors, nearest first."""
    chain: list[uuid.UUID] = [lot_id]
    links: list[LotLink] = []
    while True:
        link = (await db.execute(select(LotLink).where(LotLink.child_id == chain[-1], LotLink.state == "POSTED"))).scalar_one_or_none()
        if link is None or link.parent_id in chain:
            return chain, links
        links.append(link)
        chain.append(link.parent_id)
