"""Read models behind the linked-record screens UI-HVT-05 and UI-RES-05."""
from datetime import date, timedelta
from typing import Any, Optional

from fastapi import APIRouter, Query
from sqlalchemy import or_, select

from app.api.v1.harvest import forecast_view, pool_view, shortfall_view
from app.api.v1.orders import order_view, reservation_view
from app.core import clock
from app.core.act import Act, allow
from app.models.farming import Crop, Farm, Season
from app.models.harvest import Forecast, Shortfall, SupplyPool
from app.models.trade import COMMITTED_ORDER_STATES, Order, Reservation
from app.schemas.common import ok
from app.services.capacity import my_season_ids

router = APIRouter(prefix="/workspace", tags=["workspace"])


@router.get("/harvest-calendar")
async def harvest_calendar(start: Optional[date] = None, end: Optional[date] = None, crop_id: Optional[str] = Query(None, max_length=40), province: Optional[str] = None,
                           mine: bool = False, a: Act = allow("forecasts", "view")):
    """Current harvest windows. Growing, ready and needs-update are distinct states (FR-040)."""
    start = start or clock.today() - timedelta(days=30)
    end = end or start + timedelta(days=210)
    stmt = (
        select(Forecast, Farm, Crop, SupplyPool).join(Season, Season.id == Forecast.season_id).join(Farm, Farm.id == Season.farm_id).join(Crop, Crop.id == Season.crop_id)
        .join(SupplyPool, SupplyPool.forecast_id == Forecast.id)
        .where(Forecast.status == "PUBLISHED", Forecast.end_on >= start, Forecast.start_on <= end, Season.status != "CLOSED")
    )
    own = Forecast.season_id.in_(my_season_ids(a.org_id))
    if mine:
        stmt = stmt.where(own)
    elif not a.is_staff:
        stmt = stmt.where(or_(own, Farm.published_at.is_not(None)))
    if crop_id:
        stmt = stmt.where(Crop.name_en == crop_id)
    if province:
        stmt = stmt.where(Farm.province == province)
    rows = (await a.db.execute(stmt.order_by(Forecast.start_on, Forecast.doc_no).limit(300))).all()
    pools = {p["forecast_id"]: p for p in await pool_view(a, [p for *_, p in rows])}
    out: list[dict[str, Any]] = []
    for d, (f, farm, crop, _) in zip(await forecast_view(a, [r[0] for r in rows]), rows):
        p = pools[str(f.id)]
        out.append({**d, "farm_name": farm.display_name, "province": farm.province, "public_area": farm.public_area, "crop_name_en": crop.name_en, "crop_name_km": crop.name_km,
                    "variety": crop.variety, "available": p["available"], "frozen": p["frozen"], "phase": p["phase"],
                    "state": "HARVESTED" if p["phase"] == "FINAL" else "READY" if d["ready"] else "NEEDS_UPDATE" if d["needs_update"] else "GROWING"})
    return ok(out)


@router.get("/commitments")
async def commitments(a: Act = allow("orders", "view")):
    """Everything the selected organization has promised or is owed, with what needs attention."""
    org = a.org_id
    holds = (await a.db.execute(select(Reservation).where(or_(Reservation.buyer_id == org, Reservation.seller_id == org),
                                                          or_(Reservation.status == "CONFIRMED", (Reservation.status == "HELD") & (Reservation.expires_at > clock.now()))).order_by(Reservation.expires_at).limit(100))).scalars().all()
    orders = (await a.db.execute(select(Order).where(or_(Order.buyer_id == org, Order.seller_id == org), Order.status.in_(COMMITTED_ORDER_STATES)).order_by(Order.placed_at.desc()).limit(100))).scalars().all()
    risks = (await a.db.execute(select(Shortfall).where(Shortfall.status != "RESOLVED", Shortfall.order_id.in_(select(Order.id).where(or_(Order.buyer_id == org, Order.seller_id == org)))).order_by(Shortfall.due_at))).scalars().all()
    pools = (await a.db.execute(select(SupplyPool).where(SupplyPool.season_id.in_(my_season_ids(org))).order_by(SupplyPool.code))).scalars().all() if a.cu.has_permission("forecasts", "view") else []
    return ok({"reservations": await reservation_view(a, holds), "orders": await order_view(a, orders), "shortfalls": await shortfall_view(a, risks), "pools": await pool_view(a, pools)})
