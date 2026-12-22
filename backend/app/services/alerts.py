"""Alert outbox. Writes happen in the caller's transaction (SRS 10.4); dispatch moves due rows to the inbox and to linked chats."""
from datetime import datetime, timedelta
from typing import Any, Iterable, Optional
import uuid

from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.config import get_settings
from app.models.access import AlertTask, Membership
from app.models.auth import Notification, Role, User
from app.models.oversight import Delivery, Subscription
from app.services import telegram

MAX_ATTEMPTS = 5
BACKOFF_MINUTES = (1, 5, 30, 120)


async def members(db: AsyncSession, *org_ids: Optional[uuid.UUID]) -> list[uuid.UUID]:
    now = clock.now()
    ids = [o for o in org_ids if o]
    if not ids:
        return []
    stmt = (
        select(Membership.user_id).join(User, User.id == Membership.user_id)
        .where(Membership.organization_id.in_(ids), Membership.starts_at <= now, or_(Membership.ends_at.is_(None), Membership.ends_at > now), User.is_active.is_(True))
        .distinct()
    )
    return list((await db.execute(stmt)).scalars().all())


async def role_users(db: AsyncSession, role_code: str) -> list[uuid.UUID]:
    stmt = select(User.id).join(Role, Role.id == User.role_id).where(Role.code == role_code, User.is_active.is_(True))
    return list((await db.execute(stmt)).scalars().all())


async def queue(db: AsyncSession, user_ids: Iterable[uuid.UUID], *, kind: str, title: str, message: str = "", href: Optional[str] = None,
                entity: Any = None, due_at: Optional[datetime] = None, optional: bool = False, key: Optional[str] = None,
                watch: Optional[dict[uuid.UUID, uuid.UUID]] = None) -> int:
    """Queue one alert per user. The same `key` never reaches a user twice."""
    n = 0
    for uid in dict.fromkeys(user_ids):
        dedupe = f"{key or uuid.uuid4().hex}:{uid}"[:200]
        if key and (await db.execute(select(AlertTask.id).where(AlertTask.dedupe_key == dedupe))).first():
            continue
        db.add(AlertTask(
            user_id=uid, kind=kind, title=title[:200], message=message, href=href, optional=optional,
            entity_type=type(entity).__name__ if entity is not None else None, entity_id=str(entity.id) if entity is not None else None,
            revision=getattr(entity, "revision", None) or getattr(entity, "row_version", None) or 1,
            watchlist_id=(watch or {}).get(uid), due_at=due_at or clock.now(), dedupe_key=dedupe,
        ))
        n += 1
    await db.flush()
    return n


async def cancel(db: AsyncSession, *where: Any) -> int:
    """Cancel alerts that were not sent yet."""
    await db.flush()
    res = await db.execute(update(AlertTask).where(AlertTask.status == "PENDING", *where).values(status="CANCELLED").execution_options(synchronize_session=False))
    return res.rowcount


async def retire(db: AsyncSession, kinds: tuple[str, ...], entity: Any) -> None:
    """FR-126: a newer revision replaces these notices. Unsent ones stop, sent ones are marked as superseded."""
    ref = str(entity.id)
    await cancel(db, AlertTask.entity_type == type(entity).__name__, AlertTask.entity_id == ref, AlertTask.kind.in_(kinds))
    old = select(Notification.id).where(Notification.event_type.in_(kinds), Notification.source_ref == f"{type(entity).__name__}:{ref}")
    quiet = {"synchronize_session": False}
    await db.execute(update(Delivery).where(Delivery.notification_id.in_(old), Delivery.outcome.in_(("PENDING", "RETRY"))).values(outcome="SUPPRESSED", next_at=None, error="A newer revision replaced this alert").execution_options(**quiet))
    await db.execute(update(Notification).where(Notification.id.in_(old), Notification.state == "DELIVERED").values(state="SUPERSEDED").execution_options(**quiet))


async def _channels(db: AsyncSession, users: set[uuid.UUID]) -> tuple[dict[uuid.UUID, list[Subscription]], set[uuid.UUID]]:
    """Linked chats per user, and the users who withdrew from optional alerts."""
    chats: dict[uuid.UUID, list[Subscription]] = {}
    out, active = set(), set()
    for s in (await db.execute(select(Subscription).where(Subscription.user_id.in_(users), Subscription.consent_at.is_not(None)))).scalars().all():
        if s.channel == "TELEGRAM" and s.disabled_at is None:
            chats.setdefault(s.user_id, []).append(s)
        elif s.channel == "IN_APP":
            (active if s.disabled_at is None else out).add(s.user_id)
    return chats, out - active


async def dispatch_due(db: AsyncSession, limit: int = 500) -> int:
    """Deliver due alerts to the in-app inbox and queue the chat copies. The status guard makes a second worker a no-op. Returns the number of tasks handled."""
    now = clock.now()
    rows = (await db.execute(select(AlertTask).where(AlertTask.status == "PENDING", AlertTask.due_at <= now).order_by(AlertTask.due_at).limit(limit))).scalars().all()
    if not rows:
        return 0
    chats, withdrawn = await _channels(db, {t.user_id for t in rows})
    for t in rows:
        status = "CANCELLED" if t.optional and t.user_id in withdrawn else "SENT"
        got = await db.execute(update(AlertTask).where(AlertTask.id == t.id, AlertTask.status == "PENDING").values(status=status, sent_at=now).execution_options(synchronize_session=False))
        if got.rowcount != 1 or status != "SENT":
            continue
        n = Notification(user_id=t.user_id, title=t.title, message=t.message, href=t.href, entity_type=t.entity_type, entity_id=t.entity_id, severity="INFO" if t.optional else "WARNING",
                         event_type=t.kind, source_ref=f"{t.entity_type}:{t.entity_id}" if t.entity_id else f"alert:{t.id}", revision=t.revision, payload_ref=f"alert:{t.id}")
        db.add(n)
        await db.flush()
        for s in chats.get(t.user_id, []):
            db.add(Delivery(notification_id=n.id, subscription_id=s.id, channel=s.channel, optional=t.optional, next_at=now))
    await db.flush()
    return len(rows)


async def _tell_operations(db: AsyncSession, d: Delivery, n: Notification) -> None:
    """NFR-34: a chat copy that used up its attempts. Once a day per chat, and never about such a notice itself."""
    if n.event_type != "DELIVERY_FAILED":
        who = [*await role_users(db, "PLATFORM_ADMINISTRATOR"), *await role_users(db, "SUPER_ADMIN")]
        await queue(db, who, kind="DELIVERY_FAILED", title="A chat message could not be delivered", message=f"{d.channel}, {d.attempts} attempts: {d.error or '-'}. The alert is in the user's inbox.",
                    href=f"/alt/deliveries?open={d.id}", entity=d, key=f"delivery-failed:{d.subscription_id}:{clock.today()}")


async def attempt(db: AsyncSession, d: Delivery) -> str:
    """One durable attempt. The caller holds the row; the attempt is committed before the message leaves, so a crash cannot loop."""
    n = (await db.execute(select(Notification).where(Notification.id == d.notification_id))).scalar_one()
    s = (await db.execute(select(Subscription).where(Subscription.id == d.subscription_id))).scalar_one()
    stale = "A newer revision replaced this alert" if n.state == "SUPERSEDED" else "The channel was revoked" if s.disabled_at or s.consent_at is None else None
    if stale:
        d.outcome, d.next_at, d.error = "SUPPRESSED", None, stale
        await db.commit()
        return d.outcome
    d.attempts += 1
    wait = BACKOFF_MINUTES[min(d.attempts, len(BACKOFF_MINUTES)) - 1]
    d.outcome, d.next_at = "RETRY", clock.now() + timedelta(minutes=wait)
    text = "\n\n".join(x for x in (n.title, n.message, f"{get_settings().PUBLIC_APP_URL.rstrip('/')}{n.href}" if n.href and get_settings().PUBLIC_APP_URL else "") if x)
    chat = s.destination_ref
    await db.commit()
    r = await telegram.send(chat, text)
    if r.ok:
        d.outcome, d.next_at, d.provider_ref, d.error = "SENT", None, r.ref, None
        n.subscription_id = s.id
    elif r.permanent or d.attempts >= MAX_ATTEMPTS:
        d.outcome, d.next_at, d.error = "FAILED", None, r.error
        await _tell_operations(db, d, n)
    else:
        d.error = r.error
    await db.commit()
    return d.outcome


async def send_deliveries(db: AsyncSession, limit: int = 100) -> str:
    """FR-125: an outage only delays the chat copy. The inbox and the order are untouched."""
    ids = (await db.execute(select(Delivery.id).where(Delivery.outcome.in_(("PENDING", "RETRY")), Delivery.next_at <= clock.now()).order_by(Delivery.next_at).limit(limit))).scalars().all()
    done: dict[str, int] = {}
    for i in ids:
        d = (await db.execute(select(Delivery).where(Delivery.id == i, Delivery.outcome.in_(("PENDING", "RETRY")), Delivery.next_at <= clock.now()).with_for_update(skip_locked=True))).scalar_one_or_none()
        if d is not None:
            k = await attempt(db, d)
            done[k] = done.get(k, 0) + 1
    return ", ".join(f"{n} {k.lower()}" for k, n in sorted(done.items()))
