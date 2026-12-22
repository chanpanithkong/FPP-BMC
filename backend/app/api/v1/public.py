"""Zero-PII public storefront endpoint powering frontend-web directly from live Admin/Marketplace tables."""
from decimal import Decimal
from typing import Any, Optional
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.market import listing_facts, open_supply, stage_rules, supply_source
from app.core import clock
from app.core.database import get_db
from app.core.memo import remember
from app.models.access import Organization
from app.models.farming import Crop, Farm, Season
from app.models.harvest import SupplyPool
from app.models.market import BuyerRequest, Listing, ListingMedia, PriceBulletin
from app.models.trade import Auction
from app.schemas.common import ok
from app.services.common import get_system_settings
from app.services.fx import current_rate
from app.services.geo import centre
from app.services.resource import jsonable

router = APIRouter(prefix="/public", tags=["Public Storefront"])


async def _rollup(db: AsyncSession) -> list[tuple[str, uuid.UUID, int, Decimal]]:
    """Open supply per province and crop, over the whole market. Reused for a few seconds (MARKET_CACHE_SECONDS)."""
    async def load() -> list[tuple[str, uuid.UUID, int, Decimal]]:
        _, _, sellable, rules = open_supply()
        stmt = supply_source(Listing.search_province, Listing.crop_id, func.count(), func.sum(sellable)).where(*rules, sellable > 0).group_by(Listing.search_province, Listing.crop_id)
        return [(p or "Cambodia", c, int(n), Decimal(str(q))) for p, c, n, q in (await db.execute(stmt)).all()]

    return await remember("storefront-rollup", load)


def _by_province(rows: list[tuple[str, uuid.UUID, int, Decimal]]) -> list[dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for p, _, n, q in rows:
        e = out.setdefault(p, {"province": p, "listing_count": 0, "available_kg": Decimal(0), "crop_count": 0})
        e["listing_count"] += n
        e["available_kg"] += q
        e["crop_count"] += 1
    return [{**e, "available_kg": float(e["available_kg"])} for e in sorted(out.values(), key=lambda x: (x["listing_count"], x["available_kg"]), reverse=True)]


@router.get("/map")
async def public_map(db: AsyncSession = Depends(get_db)):
    """NFR-03 / SEC-19: one pin per province, drawn at the published centre of the province. Private farm pins are never read."""
    pins = [{**e, "latitude": c[0], "longitude": c[1]} for e in _by_province(await _rollup(db)) if (c := centre(e["province"]))]
    return ok({"pins": pins[:50], "refreshed_at": jsonable(clock.now())})


@router.get("/storefront")
async def get_public_storefront(
    crop_id: Optional[uuid.UUID] = Query(default=None),
    province: Optional[str] = Query(default=None, max_length=80),
    stage: Optional[str] = Query(default=None, pattern="^(GROWING|READY|AVAILABLE|growing|ready|available)?$"),
    q: Optional[str] = Query(default=None, max_length=120),
    limit: int = Query(default=24, ge=1, le=60),
    db: AsyncSession = Depends(get_db),
):
    """Aggregate live published listings, active crops, trending provinces, price bulletins,
    open auctions, and operator contact details from live database tables (strictly zero PII).
    """
    now = clock.now()
    settings = await get_system_settings(db)
    rate = await current_rate(db)

    # 1. Live supply. The database applies every filter, so an older listing is found too, and a suspended seller never appears.
    _, stock, sellable, rules = open_supply()
    rules = [*rules, sellable > 0]
    if crop_id:
        rules.append(Listing.crop_id == crop_id)
    if province:
        rules.append(func.lower(Listing.search_province) == province.strip().lower())
    if stage:
        rules += stage_rules(stage.upper(), stock)
    if q and q.strip():
        word = q.strip()
        rules.append(or_(
            *(c.icontains(word, autoescape=True) for c in (Listing.doc_no, Listing.headline, Listing.search_province)),
            Listing.crop_id.in_(select(Crop.id).where(or_(*(c.icontains(word, autoescape=True) for c in (Crop.name_en, Crop.name_km, Crop.variety))))),
            Season.farm_id.in_(select(Farm.id).where(Farm.display_name.icontains(word, autoescape=True))),
        ))
    source = supply_source(Listing).join(Season, Season.id == SupplyPool.season_id).where(*rules)
    found = int((await db.execute(select(func.count()).select_from(source.with_only_columns(Listing.id).subquery()))).scalar_one())
    all_listings = (await db.execute(source.order_by(Listing.published_at.desc(), Listing.id).limit(limit))).scalars().all()
    facts = await listing_facts(db, all_listings)

    # Public approved photos (metadata only; no PII)
    photos_by_listing: dict[str, list[dict[str, Any]]] = {}
    if all_listings:
        media_rows = (
            await db.execute(
                select(ListingMedia)
                .where(
                    ListingMedia.listing_id.in_([r.id for r in all_listings]),
                    ListingMedia.visibility == "PUBLIC",
                )
                .order_by(ListingMedia.taken_on.desc())
            )
        ).scalars().all()
        for m in media_rows:
            photos_by_listing.setdefault(str(m.listing_id), []).append(
                {"id": str(m.id), "caption": m.caption, "taken_on": str(m.taken_on)}
            )

    items = []
    for r in all_listings:
        f = facts[r.id]
        items.append(
            {
                "id": str(r.id),
                "doc_no": r.doc_no,
                "headline": r.headline,
                "mode": r.mode,
                "grade": r.grade,
                "grade_label": f.get("grade_label"),
                "rate": float(r.rate),
                "currency": r.currency,
                "minimum": float(r.minimum),
                "step": float(r.step),
                "available": float(f["available"]),
                "unit": f.get("unit") or "kg",
                "stage": f.get("stage"),
                "harvest_from": jsonable(f.get("harvest_from")),
                "harvest_to": jsonable(f.get("harvest_to")),
                "ready_on": jsonable(f.get("ready_on")),
                "province": f.get("province") or "Cambodia",
                "public_area": f.get("public_area"),
                "farm_name": f.get("farm_name"),
                "farm_verified": bool(f.get("farm_verified")),
                "crop_id": str(r.crop_id),
                "crop_name_en": f.get("crop_name_en"),
                "crop_name_km": f.get("crop_name_km"),
                "variety": f.get("variety"),
                "expires_at": jsonable(r.expires_at),
                "photo_count": len(photos_by_listing.get(str(r.id), [])),
            }
        )

    rollup = await _rollup(db)
    provinces = _by_province(rollup)
    crop_counts: dict[str, int] = {}
    for _, cid, n, _ in rollup:
        crop_counts[str(cid)] = crop_counts.get(str(cid), 0) + n

    # 2. Active crops catalog
    crop_rows = (
        await db.execute(select(Crop).where(Crop.retired_at.is_(None)).order_by(Crop.name_en))
    ).scalars().all()
    crops_out = [
        {
            "id": str(c.id),
            "name_en": c.name_en,
            "name_km": c.name_km,
            "variety": c.variety,
            "base_unit": c.base_unit,
            "listing_count": crop_counts.get(str(c.id), 0),
        }
        for c in crop_rows
    ]

    # 3. Published market price bulletins
    crop_by_id = {c.id: c for c in crop_rows}
    bulletin_rows = (
        await db.execute(
            select(PriceBulletin)
            .where(PriceBulletin.published_at.is_not(None), PriceBulletin.median.is_not(None))
            .order_by(PriceBulletin.period_on.desc())
            .limit(12)
        )
    ).scalars().all()
    bulletins_out = []
    for b in bulletin_rows:
        c = crop_by_id.get(b.crop_id)
        bulletins_out.append(
            {
                "id": str(b.id),
                "crop_name_en": c.name_en if c else "",
                "crop_name_km": c.name_km if c else "",
                "variety": c.variety if c else "",
                "area": b.area,
                "grade": b.grade,
                "median": float(b.median) if b.median is not None else None,
                "currency": b.currency,
                "unit": b.unit,
                "sample_count": b.sample_count,
                "period_on": str(b.period_on),
            }
        )

    # 4. Open auctions (zero bidder PII)
    auction_rows = (
        await db.execute(
            select(Auction, Listing)
            .join(Listing, Listing.id == Auction.listing_id)
            .join(Organization, Organization.id == Listing.seller_id)
            .where(Auction.status == "OPEN", Auction.closes_at > now, Organization.active.is_(True))
            .order_by(Auction.closes_at.asc())
            .limit(6)
        )
    ).all()
    auction_facts = await listing_facts(db, list({l.id: l for _, l in auction_rows}.values()))
    auctions_out = []
    for a, l in auction_rows:
        f = auction_facts[l.id]
        auctions_out.append(
            {
                "id": str(a.id),
                "doc_no": a.doc_no,
                "listing_id": str(l.id),
                "headline": l.headline,
                "crop_name_en": f.get("crop_name_en"),
                "crop_name_km": f.get("crop_name_km"),
                "province": f.get("province"),
                "minimum_rate": float(a.minimum_rate),
                "increment": float(a.increment),
                "currency": l.currency,
                "closes_at": jsonable(a.closes_at),
            }
        )

    # 5. Live aggregate counters
    verified_farms = int(
        (await db.execute(select(func.count(Farm.id)).where(Farm.verified.is_(True), Farm.published_at.is_not(None)))).scalar() or 0
    )
    open_requests = int(
        (await db.execute(select(func.count(BuyerRequest.id)).where(BuyerRequest.status == "PUBLISHED"))).scalar() or 0
    )

    return ok(
        {
            "operator": {
                "org_name_en": settings.org_name_en,
                "org_name_km": settings.org_name_km,
                "address": settings.address,
                "phone": settings.phone,
                "email": settings.email,
                "exchange_rate_khr": float(rate.rate) if rate else None,
                "vat_rate_pct": float(settings.vat_rate_pct),
            },
            "stats": {
                "active_listings": sum(p["listing_count"] for p in provinces),
                "available_listings": found,
                "verified_farms": verified_farms,
                "active_crops": len(crops_out),
                "provinces_covered": len(provinces),
                "open_auctions": len(auctions_out),
                "open_requests": open_requests,
            },
            "listings": items,
            "refreshed_at": jsonable(now),
            "trending_provinces": provinces[:8],
            "crops": crops_out,
            "price_bulletins": bulletins_out,
            "auctions": auctions_out,
        }
    )
