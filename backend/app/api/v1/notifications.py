from datetime import datetime, timezone
import uuid
from typing import Any, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import Field
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.farming import season_authority
from app.core import clock
from app.core.act import Act, allow, unavailable
from app.core.database import get_db
from app.core.deps import CurrentUser, get_current_user
from app.core.exceptions import conflict, not_found
from app.models.auth import Notification
from app.models.farming import Season
from app.models.harvest import Forecast, Readiness, SupplyPool
from app.models.oversight import Delivery
from app.schemas.common import ok
from app.services import alerts, watch
from app.services.resource import Body, jsonable

router = APIRouter(prefix="/notifications", tags=["Notifications"])


def _mine(current_user: CurrentUser):
    return or_(
        Notification.user_id == current_user.id,
        and_(Notification.user_id.is_(None), or_(Notification.role_code.is_(None), Notification.role_code == current_user.role_code)),
    )


def _view(n: Notification) -> dict[str, Any]:
    return {"id": str(n.id), "severity": n.severity, "title": n.title, "message": n.message, "href": n.href, "is_read": n.is_read, "created_at": jsonable(n.created_at),
            "event_type": n.event_type, "source_ref": n.source_ref, "revision": n.revision, "payload_ref": n.payload_ref, "state": n.state, "ack_at": jsonable(n.ack_at)}


@router.get("")
async def list_notifications(
    unread_only: bool = False, q: Optional[str] = Query(None, max_length=100), state: Optional[str] = None, event_type: Optional[str] = None, limit: int = Query(200, ge=1, le=200),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """API-ALT-008: everyone reads their own inbox; it needs no extra grant."""
    mine = _mine(current_user)
    stmt = select(Notification).where(mine).order_by(Notification.created_at.desc(), Notification.id).limit(limit)
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    if q:
        stmt = stmt.where(or_(Notification.title.ilike(f"%{q}%"), Notification.message.ilike(f"%{q}%")))
    if state:
        stmt = stmt.where(Notification.state == state)
    if event_type:
        stmt = stmt.where(Notification.event_type == event_type)
    rows = (await db.execute(stmt)).scalars().all()
    unread = (await db.execute(select(func.count(Notification.id)).where(mine, Notification.is_read.is_(False)))).scalar()
    return ok({"items": [_view(n) for n in rows], "unread": unread})


class Acknowledge(Body):
    revision: Optional[int] = Field(default=None, ge=1, description="The revision that was read")


class Generate(Body):
    forecast_id: uuid.UUID
    event: str = Field(pattern="^(HARVEST_WINDOW|HARVEST_READY)$")


@router.post("/generate")
async def generate_notifications(body: Generate, a: Act = allow("alerts", "manage")):
    """API-ALT-011 / FR-123: the grower tells buyers who watch this harvest or hold a trade on it. Each event reaches a buyer once."""
    f = await a.find(Forecast, body.forecast_id, Forecast.status == "PUBLISHED")
    season = await a.find(Season, f.season_id)
    await season_authority(a, season)
    pool = await a.find(SupplyPool, (await a.db.execute(select(SupplyPool.id).where(SupplyPool.season_id == season.id))).scalar_one())
    _, farm, crop, _ = await watch.context(a.db, pool)
    if body.event == "HARVEST_READY":
        ready = (await a.db.execute(select(Readiness).where(Readiness.forecast_id == f.id, Readiness.confirmed_at.is_not(None), Readiness.withdrawn_at.is_(None)))).scalars().first()
        if ready is None:
            raise conflict("READINESS_REQUIRED", "Confirm the harvest as ready first", "សូមបញ្ជាក់ថាការប្រមូលផលរួចរាល់ជាមុន")
        n = await watch.announce_readiness(a.db, pool, ready, True)
    else:
        follow = await watch.watchers(a.db, season.crop_id, farm.province, (f.start_on, f.end_on))
        common: dict[str, Any] = {"kind": "HARVEST_WINDOW", "title": f"{crop.name_en} {crop.variety} at {farm.display_name}: harvest {f.start_on} to {f.end_on}", "message": farm.public_area, "href": "/hvt/workspace", "entity": f, "key": f"window:{f.id}"}
        n = await alerts.queue(a.db, await watch.party_users(a.db, pool.id), **common) + await alerts.queue(a.db, follow, optional=True, watch=follow, **common)
    await a.audit("NOTIFY", f, event=body.event, queued=n)
    await a.db.commit()
    return ok({"event": body.event, "queued": n})


async def _find(db: AsyncSession, cu: CurrentUser, id: uuid.UUID) -> Notification:
    n = (await db.execute(select(Notification).where(Notification.id == id, _mine(cu)))).scalar_one_or_none()
    if n is None:
        raise unavailable()
    return n


@router.get("/{id}")
async def get_notification(id: uuid.UUID, cu: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """API-ALT-009"""
    return ok(_view(await _find(db, cu, id)))


@router.get("/{id}/history")
async def notification_history(id: uuid.UUID, cu: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """API-ALT-012: delivery, chat attempts and acknowledgement, each on its own line."""
    n = await _find(db, cu, id)
    out = [{"action": "DELIVERED", "at": jsonable(n.created_at), "role_code": None, "status": "INBOX", "reason": None}]
    for d in (await db.execute(select(Delivery).where(Delivery.notification_id == n.id).order_by(Delivery.created_at))).scalars().all():
        out.append({"action": d.channel, "at": jsonable(d.updated_at or d.created_at), "role_code": None, "status": d.outcome, "reason": d.error})
    if n.ack_at:
        out.append({"action": "ACKNOWLEDGED", "at": jsonable(n.ack_at), "role_code": cu.role_code, "status": n.state, "reason": None})
    return ok(out)


@router.post("/{id}/acknowledge")
async def acknowledge(id: uuid.UUID, body: Acknowledge, a: Act = allow("alerts", "manage")):
    """API-ALT-010 / FR-124 / FR-129: "I have read it". It creates no hold and no signature."""
    await _find(a.db, a.cu, id)
    n = await a.lock(Notification, id, Notification.user_id == a.cu.id)
    if n.state == "SUPERSEDED" or (body.revision is not None and body.revision != n.revision):
        raise conflict("INVALID_STATE", "A newer notice replaced this one. Read the latest.", "មានការជូនដំណឹងថ្មីជំនួស។ សូមអានដំណឹងចុងក្រោយ។", {"current": n.state, "revision": n.revision})
    if n.ack_at is None:
        n.state, n.ack_at, n.is_read, n.read_at = "ACKNOWLEDGED", clock.now(), True, n.read_at or clock.now()
        await a.audit("ACKNOWLEDGE", n, revision=n.revision)
        await a.db.commit()
    return ok(_view(n))


@router.post("/{notification_id}/read")
async def mark_read(notification_id: uuid.UUID, current_user: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    n = (await db.execute(select(Notification).where(Notification.id == notification_id, _mine(current_user)))).scalar_one_or_none()
    if not n:
        raise not_found("Notification")
    n.is_read = True
    n.read_at = datetime.now(timezone.utc)
    await db.commit()
    return ok({"id": str(n.id), "is_read": True})


@router.post("/read-all")
async def mark_all_read(current_user: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(Notification).where(_mine(current_user), Notification.is_read == False))).scalars().all()  # noqa: E712
    now = datetime.now(timezone.utc)
    for n in rows:
        n.is_read = True
        n.read_at = now
    await db.commit()
    return ok({"updated": len(rows)})


async def notify(db: AsyncSession, *, title: str, message: str = "", severity: str = "INFO", href: str | None = None,
                 user_id: uuid.UUID | None = None, role_code: str | None = None, entity_type: str | None = None,
                 entity_id: str | None = None) -> Notification:
    """Helper for business modules: create an in-app notification (caller commits)."""
    n = Notification(title=title, message=message, severity=severity, href=href, user_id=user_id, role_code=role_code,
                     entity_type=entity_type, entity_id=entity_id)
    db.add(n)
    await db.flush()
    return n
