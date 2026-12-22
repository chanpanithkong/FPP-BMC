"""Clean-up of old records (SRS SEC-23).

Nothing is deleted until an administrator sets a period, because the SRS leaves the periods to the finance and legal advisers.
Trades, payments, evidence files, the audit log and the operation keys of commands are never part of it (SRS 15, SEC-27).
A record that belongs to an open case, or to a person in one, stays for as long as the case is open.
"""
from datetime import datetime, timedelta
from typing import Any
import uuid

from sqlalchemy import delete, func, or_, select, union
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.models.access import Membership
from app.models.auth import LoginHistory, Notification, RefreshToken
from app.models.fulfilment import Dispute
from app.models.harvest import Shortfall
from app.models.oversight import Appeal, Complaint
from app.models.trade import Order
from app.services.common import get_system_settings

KEY = "retention_days"
MIN_DAYS, MAX_DAYS = 30, 3650
BATCH = 1000


DISPUTES = Dispute.status != "RESOLVED"
SHORTFALLS = Shortfall.status == "DISPUTED"
COMPLAINTS = Complaint.status != "CLOSED"
APPEALS = Appeal.status != "DECIDED"


def held_users() -> Any:
    """Every member, past ones included, of an organization in an open case, and the people named in the case."""
    orders = union(select(Dispute.order_id).where(DISPUTES), select(Shortfall.order_id).where(SHORTFALLS)).subquery()
    orgs = union(
        select(Order.buyer_id).where(Order.id.in_(select(orders.c[0]))),
        select(Order.seller_id).where(Order.id.in_(select(orders.c[0]))),
        select(Complaint.target_org_id).where(COMPLAINTS),
        select(Complaint.reporter_org_id).where(COMPLAINTS, Complaint.reporter_org_id.is_not(None)),
        select(Appeal.requester_org_id).where(APPEALS),
    ).subquery()
    return union(
        select(Membership.user_id).where(Membership.organization_id.in_(select(orgs.c[0]))),
        select(Dispute.opened_by).where(DISPUTES),
        select(Dispute.owner_id).where(DISPUTES),
        select(Complaint.reporter_id).where(COMPLAINTS),
        select(Complaint.owner_id).where(COMPLAINTS),
        select(Appeal.requester_id).where(APPEALS),
    )


async def held_records(db: AsyncSession) -> list[str]:
    """Ids of the cases and their orders, as they appear in notifications."""
    ids: set[uuid.UUID] = set()
    for pair in (select(Dispute.id, Dispute.order_id).where(DISPUTES), select(Shortfall.id, Shortfall.order_id).where(SHORTFALLS), select(Appeal.id, Appeal.complaint_id).where(APPEALS)):
        for row in (await db.execute(pair)).all():
            ids |= set(row)
    ids |= set((await db.execute(select(Complaint.id).where(COMPLAINTS))).scalars().all())
    return sorted(str(i) for i in ids)


def _old(kind: str, before: datetime) -> tuple[Any, Any, Any]:
    """Model, its person, and which rows are old enough."""
    if kind == "sign_ins":
        return LoginHistory, LoginHistory.user_id, LoginHistory.created_at < before
    if kind == "sessions":
        return RefreshToken, RefreshToken.user_id, RefreshToken.expires_at < before
    return Notification, Notification.user_id, (Notification.created_at < before) & Notification.is_read.is_(True)


KINDS = ("sign_ins", "sessions", "notifications")


async def _due(db: AsyncSession, kind: str, days: int) -> tuple[Any, Any, Any]:
    """Model, condition for the rows to delete, and condition for the old rows that an open case keeps."""
    model, person, old = _old(kind, clock.now() - timedelta(days=days))
    keep = [person.in_(held_users())]
    if model is Notification:
        refs = await held_records(db)
        keep += [Notification.entity_id.in_(refs), *(Notification.href.contains(r) | Notification.source_ref.contains(r) for r in refs)]
    held = func.coalesce(or_(*keep), False)
    return model, old & held.is_(False), old & held.is_(True)


async def periods(db: AsyncSession) -> dict[str, int | None]:
    saved = ((await get_system_settings(db)).extra or {}).get(KEY) or {}
    return {k: saved.get(k) for k in KINDS}


async def preview(db: AsyncSession, days: dict[str, int | None]) -> list[dict[str, Any]]:
    """What the next run would delete and what it would keep because of an open case."""
    out = []
    for kind in KINDS:
        n = days.get(kind)
        due = kept = 0
        if n:
            model, gone, held = await _due(db, kind, n)
            due, kept = [(await db.execute(select(func.count(model.id)).where(w))).scalar_one() for w in (gone, held)]
        out.append({"kind": kind, "days": n, "due": due, "kept_for_cases": kept})
    return out


async def run(db: AsyncSession) -> str:
    done = []
    for kind, days in (await periods(db)).items():
        if not days:
            continue
        model, gone, _ = await _due(db, kind, days)
        total = 0
        while ids := (await db.execute(select(model.id).where(gone).limit(BATCH))).scalars().all():
            # The condition is checked again, so a case opened in this moment still protects its rows.
            n = (await db.execute(delete(model).where(model.id.in_(ids), gone).execution_options(synchronize_session=False))).rowcount
            await db.commit()
            total += n
            if not n:
                break
        if total:
            done.append(f"{total} {kind.replace('_', '-')}")
    return f"Deleted: {', '.join(done)}" if done else "Nothing to delete"
