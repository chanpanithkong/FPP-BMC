"""Shipment custody, arrival and grading effects shared by M11 and M12."""
from decimal import Decimal
from typing import Any, Optional
import base64
import hashlib
import hmac
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.act import Act
from app.core.config import get_settings
from app.core.exceptions import conflict
from app.models.access import Membership, Organization
from app.models.auth import Role, User
from app.models.contract import Agreement, Schedule
from app.models.fulfilment import SHIPMENT_TRANSITIONS, Cargo, Decision, Dispute, Handoff, Inspection, Shipment
from app.models.harvest import Lot
from app.models.kf_base import ZERO
from app.models.oversight import Complaint
from app.models.trade import ORDER_TRANSITIONS, Allocation, Order, OrderLine, Reservation
from app.services import alerts, capacity, stock
from app.services.agreement_service import current_lines
from app.services.common import assert_transition


async def _sum(db: AsyncSession, column: Any, *where: Any) -> Decimal:
    await db.flush()
    return Decimal(str((await db.execute(select(func.coalesce(func.sum(column), 0)).where(*where))).scalar()))


async def schedule_in_use(db: AsyncSession, schedule_id: uuid.UUID) -> bool:
    return (await db.execute(select(Shipment.id).where(Shipment.schedule_id == schedule_id, Shipment.attempt > 0, Shipment.status != "RETURNED"))).first() is not None


# ---------------------------------------------------------------- cargo
async def assigned_quantity(db: AsyncSession, order_id: uuid.UUID, lot_id: uuid.UUID) -> Decimal:
    res = select(OrderLine.reservation_id).where(OrderLine.order_id == order_id, OrderLine.state == "CURRENT")
    return await _sum(db, Allocation.quantity, Allocation.reservation_id.in_(res), Allocation.lot_id == lot_id, Allocation.released_at.is_(None))


async def loaded_quantity(db: AsyncSession, order_id: uuid.UUID, lot_id: uuid.UUID) -> Decimal:
    """Weight on any shipment of the order that was not returned (FR-099)."""
    return await _sum(db, Cargo.quantity, Cargo.shipment_id == Shipment.id, Shipment.order_id == order_id, Shipment.status != "RETURNED", Cargo.lot_id == lot_id, Cargo.removed_at.is_(None))


async def manifest(db: AsyncSession, shipment_id: uuid.UUID) -> list[Cargo]:
    await db.flush()
    return list((await db.execute(select(Cargo).where(Cargo.shipment_id == shipment_id, Cargo.removed_at.is_(None)).order_by(Cargo.created_at))).scalars().all())


async def lot_row(a: Act, lot_id: uuid.UUID) -> Lot:
    return await a.lock(Lot, lot_id)


# ---------------------------------------------------------------- custody
def release_code(s: Shipment) -> str:
    """Known to the buyer only, new for every attempt. The shipment number alone releases nothing (FR-103)."""
    mac = hmac.new(get_settings().JWT_SECRET_KEY.encode(), f"release:{s.id}:{s.attempt}".encode(), hashlib.sha256).digest()
    return base64.b32encode(mac)[:8].decode()


def code_matches(s: Shipment, given: Optional[str]) -> bool:
    return bool(given) and hmac.compare_digest(release_code(s), given.strip().upper().replace(" ", "").replace("-", ""))


async def org_name(db: AsyncSession, org_id: uuid.UUID) -> str:
    return (await db.execute(select(Organization.name_en).where(Organization.id == org_id))).scalar_one()


async def user_name(db: AsyncSession, user_id: Optional[uuid.UUID]) -> str:
    return (await db.execute(select(User.full_name_en).where(User.id == user_id))).scalar() or "-"


async def holder(db: AsyncSession, s: Shipment, seller_id: uuid.UUID) -> str:
    """FR-100: the last confirmed holder. A recorded but unconfirmed arrival changes nothing."""
    await db.flush()
    last = (await db.execute(select(Handoff.next_holder).where(Handoff.shipment_id == s.id, Handoff.confirmed_at.is_not(None)).order_by(Handoff.confirmed_at.desc(), Handoff.created_at.desc()).limit(1))).scalar()
    return last or await org_name(db, seller_id)


async def pending_handoff(db: AsyncSession, s: Shipment) -> Optional[Handoff]:
    await db.flush()
    return (await db.execute(select(Handoff).where(Handoff.shipment_id == s.id, Handoff.confirmed_at.is_(None)).order_by(Handoff.created_at.desc()).limit(1))).scalar_one_or_none()


async def hand_over(a: Act, s: Shipment, order: Order, kind: str, next_holder: str, *, org: Optional[uuid.UUID] = None, user: Optional[uuid.UUID] = None, confirmed: bool, key: str) -> Handoff:
    h = Handoff(shipment_id=s.id, actor_id=a.cu.id, previous_holder=await holder(a.db, s, order.seller_id), next_holder=next_holder, next_org_id=org, next_user_id=user, kind=kind, at_time=clock.now(), event_key=key[:160],
                confirmed_at=clock.now() if confirmed else None, confirmed_by=a.cu.id if confirmed else None, created_by=a.cu.id)
    a.db.add(h)
    await a.audit("HANDOFF", h, kind=kind, to=next_holder)
    return h


async def lock_trade(a: Act, order_id: uuid.UUID) -> tuple[dict[uuid.UUID, Any], Order]:
    """Pools, then the order: the same lock order as every capacity command."""
    ids = (await a.db.execute(select(Reservation.pool_id).join(OrderLine, OrderLine.reservation_id == Reservation.id).where(OrderLine.order_id == order_id).distinct())).scalars().all()
    return await capacity.lock_pools(a.db, list(ids)), await a.lock(Order, order_id)


async def deliver(a: Act, s: Shipment, order: Order, pools: dict[uuid.UUID, Any]) -> None:
    """Verified arrival. It proves receipt only; quality is decided in grading (FR-101)."""
    assert_transition(SHIPMENT_TRANSITIONS, s.status, "DELIVERED", "Shipment")
    for c in await manifest(a.db, s.id):
        await stock.transfer(a.db, await lot_row(a, c.lot_id), c.quantity, "ARRIVAL", stock.TRANSIT, stock.BUYER, s.doc_no, s.destination_ref, f"arrive:{s.id}:{c.lot_id}", a.cu.id)
    s.status, s.delivered_at = "DELIVERED", clock.now()
    await a.audit("DELIVER", s)
    if s.schedule_id:
        plan = await a.lock(Schedule, s.schedule_id)
        plan.state = "DELIVERED"
        await a.audit("DELIVER", plan, state=plan.state)
    lines = await current_lines(a.db, order.id)
    total = await _sum(a.db, Cargo.quantity, Cargo.shipment_id == Shipment.id, Shipment.order_id == order.id, Shipment.status == "DELIVERED", Cargo.removed_at.is_(None))
    if order.status == "ALLOCATED" and total == sum((x.qty for x in lines), ZERO):
        assert_transition(ORDER_TRANSITIONS, order.status, "DELIVERED", "Order")
        order.status = "DELIVERED"
        for x in lines:
            pool = pools[(await a.find(Reservation, x.reservation_id)).pool_id]
            pool.committed -= x.qty
            pool.consumed += x.qty
        await a.audit("DELIVER", order)
    await alerts.queue(a.db, await alerts.members(a.db, order.buyer_id, order.seller_id), kind="SHIPMENT", title=f"{s.doc_no} arrived", message="Inspect the goods to accept them.", href=f"/log/shipments?open={s.id}", entity=s, key=f"arrived:{s.id}")


async def give_back(a: Act, s: Shipment) -> None:
    """FAILED -> RETURNED: the load is at the farm again and stays assigned to the order."""
    assert_transition(SHIPMENT_TRANSITIONS, s.status, "RETURNED", "Shipment")
    for c in await manifest(a.db, s.id):
        await stock.transfer(a.db, await lot_row(a, c.lot_id), c.quantity, "RETURN", stock.TRANSIT, stock.FARM, s.doc_no, s.origin_ref, f"return:{s.id}:{c.lot_id}", a.cu.id)
    s.status = "RETURNED"
    await a.audit("RETURN", s)


# ---------------------------------------------------------------- grading
async def agreed_standard(db: AsyncSession, order: Order, lot: Lot) -> tuple[str, list[dict[str, str]]]:
    """FR-088: the criteria the parties signed. Without an agreement, the specification frozen in the order."""
    await db.flush()
    g = (await db.execute(select(Agreement).where(Agreement.order_id == order.id, Agreement.status.in_(("ACTIVE", "FULFILLED"))))).scalars().first()
    if g is not None:
        return f"{g.doc_no} r{g.revision}", list(g.terms["criteria"])
    ln = next((x for x in await current_lines(db, order.id) if x.grade == lot.grade), None) or (await current_lines(db, order.id))[0]
    return f"{ln.snapshot['listing_no']} r{ln.snapshot['listing_revision']}", [{"name": "Grade", "limit": f"{ln.grade}: {ln.snapshot.get('grade_label') or '-'}"}]


async def arrived_quantity(db: AsyncSession, order_id: uuid.UUID, lot_id: uuid.UUID) -> Decimal:
    """Delivered weight of the lot that no inspection covers yet."""
    came = await _sum(db, Cargo.quantity, Cargo.shipment_id == Shipment.id, Shipment.order_id == order_id, Shipment.status == "DELIVERED", Cargo.lot_id == lot_id, Cargo.removed_at.is_(None))
    return came - await _sum(db, Inspection.presented, Inspection.order_id == order_id, Inspection.lot_id == lot_id)


async def unit_price(db: AsyncSession, order: Order, lot_id: uuid.UUID) -> Decimal:
    rid = (await db.execute(select(Allocation.reservation_id).join(OrderLine, OrderLine.reservation_id == Allocation.reservation_id).where(OrderLine.order_id == order.id, Allocation.lot_id == lot_id).limit(1))).scalar()
    return next((x.unit_price for x in await current_lines(db, order.id) if x.reservation_id == rid), ZERO)


async def post_outcome(a: Act, i: Inspection, d: Decision, accepted: Decimal, rejected: Decimal, disposition: Optional[str], ref: Optional[str]) -> None:
    """Accepted weight is the buyer's. Rejected weight goes back or is destroyed. Pending weight stays in disputed custody (FR-083)."""
    lot = await lot_row(a, i.lot_id)
    key = f"decision:{d.id}"
    if accepted > 0:
        await stock.transfer(a.db, lot, accepted, "ACCEPTED", stock.BUYER, None, i.doc_no, "", f"{key}:accept", a.cu.id)
    if rejected > 0 and disposition == "RETURN":
        await stock.transfer(a.db, lot, rejected, "REJECTED", stock.BUYER, stock.FARM, i.doc_no, lot.location, f"{key}:reject", a.cu.id, ref)
    elif rejected > 0:
        await stock.transfer(a.db, lot, rejected, "DISPOSAL", stock.BUYER, None, i.doc_no, "", f"{key}:reject", a.cu.id, ref)


# ---------------------------------------------------------------- independent reviewers
async def case_owner(db: AsyncSession, orgs: list[uuid.UUID], skip: Optional[set[uuid.UUID]] = None) -> uuid.UUID:
    """A named moderator with the fewest open cases who belongs to none of the parties (FR-095, FR-117, FR-120)."""
    await db.flush()
    tied = select(Membership.user_id).where(Membership.organization_id.in_(orgs))
    stmt = select(User.id).join(Role, Role.id == User.role_id).where(Role.code == "MARKETPLACE_MODERATOR", User.is_active.is_(True), User.id.not_in(tied)).order_by(User.created_at, User.id)
    people = [u for u in (await db.execute(stmt)).scalars().all() if u not in (skip or set())]
    if not people:
        raise conflict("NO_INDEPENDENT_REVIEWER", "No independent reviewer is available", "មិនមានអ្នកពិនិត្យឯករាជ្យទេ")
    load = {u: 0 for u in people}
    for model in (Dispute, Complaint):
        done = "RESOLVED" if model is Dispute else "CLOSED"
        for u, n in (await db.execute(select(model.owner_id, func.count()).where(model.status != done, model.owner_id.in_(people)).group_by(model.owner_id))).all():
            load[u] += n
    return min(people, key=lambda u: (load[u], people.index(u)))
