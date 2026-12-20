"""Keeps listings.search_province / search_from / search_to equal to the farm and the current forecast (NFR-02).

PostgreSQL can only walk an index in sort order when filter and order live in one table, so a listing carries a copy of these
three values. The copy decides which rows are looked at first; the real tables are checked again before a row is shown.
"""
from typing import Any

from sqlalchemy import event, inspect, or_, select, update
from sqlalchemy.orm import Session

from app.models.farming import Farm, Season
from app.models.harvest import Forecast, SupplyPool
from app.models.market import Listing


def _changed(row: Any, *names: str) -> bool:
    attrs = inspect(row).attrs
    return any(attrs[n].history.has_changes() for n in names)


def refresh(*pools: Any) -> Any:
    """UPDATE statement for the listings of the pools that match the conditions (all pools without conditions)."""
    t, pool, season = Listing.__table__, SupplyPool.__table__, Season.__table__
    farm, forecast = Farm.__table__, Forecast.__table__
    province = select(farm.c.province).join(season, season.c.farm_id == farm.c.id).join(pool, pool.c.season_id == season.c.id).where(pool.c.id == t.c.pool_id).correlate(t).scalar_subquery()
    first, last = (select(c).join(pool, pool.c.forecast_id == forecast.c.id).where(pool.c.id == t.c.pool_id).correlate(t).scalar_subquery() for c in (forecast.c.start_on, forecast.c.end_on))
    stmt = update(t).values(search_province=province, search_from=first, search_to=last, updated_at=t.c.updated_at)
    if pools:
        return stmt.where(t.c.pool_id.in_(select(pool.c.id).join(season, season.c.id == pool.c.season_id).where(*pools)))
    return stmt.where(or_(t.c.search_province.is_distinct_from(province), t.c.search_from.is_distinct_from(first), t.c.search_to.is_distinct_from(last)))


@event.listens_for(Session, "after_flush")
def _follow(session: Session, _ctx: Any) -> None:
    pools, forecasts, farms = set(), set(), set()
    for row in session.new:
        if isinstance(row, Listing):
            pools.add(row.pool_id)
    for row in session.dirty:
        if isinstance(row, Listing) and _changed(row, "pool_id"):
            pools.add(row.pool_id)
        elif isinstance(row, SupplyPool) and _changed(row, "forecast_id", "season_id"):
            pools.add(row.id)
        elif isinstance(row, Forecast) and _changed(row, "start_on", "end_on"):
            forecasts.add(row.id)
        elif isinstance(row, Farm) and _changed(row, "province"):
            farms.add(row.id)
    hit = [c.in_(ids) for c, ids in ((SupplyPool.__table__.c.id, pools), (SupplyPool.__table__.c.forecast_id, forecasts), (Season.__table__.c.farm_id, farms)) if ids]
    if hit:
        session.connection().execute(refresh(or_(*hit)))
