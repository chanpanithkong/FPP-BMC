"""Who cares about a change: watchlist matching and harvest notices (FR-032, FR-034, FR-041)."""
from datetime import date, datetime, timedelta
from typing import Any, Optional
import uuid

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.config import get_settings
from app.models.farming import Crop, Farm, Season
from app.models.harvest import Forecast, SupplyPool
from app.models.market import Listing, Watchlist
from app.models.trade import COMMITTED_ORDER_STATES, Order, Reservation
from app.services import alerts, capacity
from app.services.resource import utc


async def watchers(db: AsyncSession, crop_id: uuid.UUID, province: str, *windows: tuple[date, date]) -> dict[uuid.UUID, uuid.UUID]:
    """user -> watchlist for subscribed criteria that match crop, area and any of the windows."""
    overlap = or_(*[and_(Watchlist.earliest <= end, Watchlist.latest >= start) for start, end in windows])
    rows = (await db.execute(select(Watchlist).where(Watchlist.subscribed.is_(True), Watchlist.crop_id == crop_id, overlap))).scalars().all()
    return {w.user_id: w.id for w in rows if not w.area or province in w.area}


def watch_matches(w: Watchlist, listing: Listing, farm: Farm, forecast: Forecast, available: Any) -> bool:
    """FR-041: crop, area, dates, quantity and price must all fit."""
    return (
        w.crop_id == listing.crop_id and (not w.area or farm.province in w.area) and w.earliest <= forecast.end_on and w.latest >= forecast.start_on
        and available >= w.min_qty and listing.minimum <= max(w.min_qty, available)
        and (w.max_price is None or (w.currency == listing.currency and listing.rate <= w.max_price))
    )


async def context(db: AsyncSession, pool: SupplyPool) -> tuple[Season, Farm, Crop, Forecast]:
    row = (await db.execute(
        select(Season, Farm, Crop).join(Farm, Farm.id == Season.farm_id).join(Crop, Crop.id == Season.crop_id).where(Season.id == pool.season_id)
    )).one()
    forecast = (await db.execute(select(Forecast).where(Forecast.id == pool.forecast_id))).scalar_one()
    return row[0], row[1], row[2], forecast


async def party_users(db: AsyncSession, pool_id: uuid.UUID) -> list[uuid.UUID]:
    """Members of buyers with a live hold or order on the pool."""
    stmt = (
        select(Reservation.buyer_id).outerjoin(Order, Order.reservation_id == Reservation.id)
        .where(Reservation.pool_id == pool_id, or_(Reservation.status.in_(("HELD", "CONFIRMED")), Order.status.in_(COMMITTED_ORDER_STATES))).distinct()
    )
    return await alerts.members(db, *(await db.execute(stmt)).scalars().all())


async def announce_listing(db: AsyncSession, listing: Listing) -> int:
    pool = (await db.execute(select(SupplyPool).where(SupplyPool.id == listing.pool_id))).scalar_one()
    _, farm, crop, forecast = await context(db, pool)
    free = await capacity.available_for(db, listing, pool)
    rows = (await db.execute(select(Watchlist).where(Watchlist.subscribed.is_(True), Watchlist.crop_id == listing.crop_id))).scalars().all()
    hits = {w.user_id: w.id for w in rows if watch_matches(w, listing, farm, forecast, free)}
    return await alerts.queue(db, hits, kind="LISTING_MATCH", title=f"{crop.name_en} {crop.variety} in {farm.province}: new supply for your watchlist",
                              message=f"{listing.headline}. Harvest {forecast.start_on} to {forecast.end_on}.", href=f"/mkt/workspace?listing={listing.id}",
                              entity=listing, optional=True, key=f"listing:{listing.id}:{listing.revision}", watch=hits)


async def schedule_planning(db: AsyncSession, pool: SupplyPool, season: Season, farm: Farm, forecast: Forecast) -> None:
    """Seven days before the window: the grower reviews the forecast, watchers plan their purchase."""
    d = forecast.start_on - timedelta(days=get_settings().PLANNING_REMINDER_DAYS)
    due = utc(datetime(d.year, d.month, d.day, 8, tzinfo=clock.LOCAL_TZ))
    if forecast.start_on < clock.today():
        return
    due = max(due, clock.now())
    await alerts.queue(db, [season.owner_id], kind="FORECAST_REVIEW", title=f"{season.doc_no}: review your harvest forecast",
                       message=f"The window starts on {forecast.start_on}.", href=f"/hvt/forecasts?open={forecast.id}", entity=pool, due_at=due, key=f"plan:{forecast.id}")
    watch = await watchers(db, season.crop_id, farm.province, (forecast.start_on, forecast.end_on))
    watch.pop(season.owner_id, None)
    await alerts.queue(db, watch, kind="HARVEST_WINDOW", title=f"A harvest you watch starts on {forecast.start_on}", message=farm.public_area,
                       href="/hvt/workspace", entity=pool, due_at=due, optional=True, key=f"plan:{forecast.id}", watch=watch)


async def announce_revision(db: AsyncSession, pool: SupplyPool, season: Season, farm: Farm, old: Forecast, new: Forecast) -> None:
    """FR-026 / FR-034: cancel obsolete reminders, then one notice per affected subscriber."""
    await alerts.retire(db, ("FORECAST_REVIEW", "HARVEST_WINDOW"), pool)
    await alerts.retire(db, ("FORECAST_REVISED", "HARVEST_WINDOW"), old)
    moved = (old.start_on, old.end_on) != (new.start_on, new.end_on)
    text = f"Window {old.start_on} to {old.end_on} is now {new.start_on} to {new.end_on}." if moved else "The expected quantity changed. The window is the same."
    title = f"Harvest revision {new.revision} for {farm.display_name}"
    parties = await party_users(db, pool.id)
    await alerts.queue(db, parties, kind="FORECAST_REVISED", title=title, message=text, href=f"/hvt/forecasts?open={new.id}", entity=new, key=f"revision:{new.id}")
    watch = await watchers(db, season.crop_id, farm.province, (old.start_on, old.end_on), (new.start_on, new.end_on))
    await alerts.queue(db, watch, kind="FORECAST_REVISED", title=title, message=text, href=f"/hvt/forecasts?open={new.id}", entity=new, optional=True, key=f"revision:{new.id}", watch=watch)
    await schedule_planning(db, pool, season, farm, new)


async def announce_readiness(db: AsyncSession, pool: SupplyPool, readiness: Any, ready: bool, reason: Optional[str] = None) -> int:
    """FR-031 / FR-032"""
    season, farm, crop, forecast = await context(db, pool)
    kind = "HARVEST_READY" if ready else "READINESS_WITHDRAWN"
    if not ready:
        await alerts.retire(db, ("HARVEST_READY",), readiness)
    title = f"{crop.name_en} {crop.variety} at {farm.display_name} is ready" if ready else f"Correction: {crop.name_en} {crop.variety} at {farm.display_name} is not ready"
    text = f"Available from {readiness.available_on}." if ready else (reason or "")
    common: dict[str, Any] = {"kind": kind, "title": title, "message": text, "href": "/hvt/workspace", "entity": readiness, "key": f"{kind.lower()}:{readiness.id}:{readiness.row_version}"}
    n = await alerts.queue(db, await party_users(db, pool.id), **common)
    watch = await watchers(db, season.crop_id, farm.province, (forecast.start_on, forecast.end_on))
    return n + await alerts.queue(db, watch, optional=True, watch=watch, **common)
