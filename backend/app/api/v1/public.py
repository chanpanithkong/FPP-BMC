"""Zero-PII public storefront endpoint powering frontend-web directly from live Admin/Marketplace tables."""
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.market import listing_facts
from app.core import clock
from app.core.database import get_db
from app.models.farming import Crop, Farm
from app.models.market import BuyerRequest, Listing, ListingMedia, PriceBulletin
from app.models.trade import Auction
from app.schemas.common import ok
from app.services.common import get_system_settings
from app.services.resource import jsonable

router = APIRouter(prefix="/public", tags=["Public Storefront"])


@router.get("/storefront")
async def get_public_storefront(
    crop_id: str | None = Query(default=None),
    province: str | None = Query(default=None),
    stage: str | None = Query(default=None),
    q: str | None = Query(default=None),
    limit: int = Query(default=24, ge=1, le=60),
    db: AsyncSession = Depends(get_db),
):
    """Aggregate live published listings, active crops, trending provinces, price bulletins,
    open auctions, and operator contact details from live database tables (strictly zero PII).
    """
    now = clock.now()
    settings = await get_system_settings(db)

    # 1. Live published, non-expired listings
    stmt = (
        select(Listing)
        .where(Listing.status == "PUBLISHED", Listing.expires_at > now)
        .order_by(Listing.created_at.desc())
        .limit(120)
    )
    all_listings = (await db.execute(stmt)).scalars().all()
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

    # Build zero-PII storefront items and demand/province rankings
    province_rollup: dict[str, dict[str, Any]] = {}
    crop_counts: dict[str, int] = {}
    items: list[dict[str, Any]] = []

    for r in all_listings:
        f = facts.get(r.id)
        if not f:
            continue
        avail = Decimal(str(f.get("available") or 0))
        if avail <= 0:
            continue

        prov = str(f.get("province") or "Cambodia")
        entry = province_rollup.setdefault(
            prov,
            {"province": prov, "listing_count": 0, "available_kg": Decimal(0), "crops": set()},
        )
        entry["listing_count"] += 1
        entry["available_kg"] += avail
        entry["crops"].add(str(f.get("crop_name_en") or ""))

        cid = str(r.crop_id)
        crop_counts[cid] = crop_counts.get(cid, 0) + 1

        # Apply optional search filters
        if crop_id and cid != crop_id:
            continue
        if province and prov.lower() != province.lower():
            continue
        if stage and str(f.get("stage") or "").upper() != stage.upper():
            continue
        if q:
            hay = " ".join(
                [
                    r.doc_no or "",
                    r.headline or "",
                    str(f.get("crop_name_en") or ""),
                    str(f.get("crop_name_km") or ""),
                    str(f.get("variety") or ""),
                    prov,
                    str(f.get("farm_name") or ""),
                ]
            ).lower()
            if q.lower() not in hay:
                continue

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
                "available": float(avail),
                "unit": f.get("unit") or "kg",
                "stage": f.get("stage"),
                "harvest_from": jsonable(f.get("harvest_from")),
                "harvest_to": jsonable(f.get("harvest_to")),
                "ready_on": jsonable(f.get("ready_on")),
                "province": prov,
                "public_area": f.get("public_area"),
                "farm_name": f.get("farm_name"),
                "farm_verified": bool(f.get("farm_verified")),
                "crop_id": cid,
                "crop_name_en": f.get("crop_name_en"),
                "crop_name_km": f.get("crop_name_km"),
                "variety": f.get("variety"),
                "expires_at": jsonable(r.expires_at),
                "photo_count": len(photos_by_listing.get(str(r.id), [])),
            }
        )

    trending_provinces = [
        {
            "province": v["province"],
            "listing_count": v["listing_count"],
            "available_kg": float(v["available_kg"]),
            "crop_count": len(v["crops"]),
        }
        for v in sorted(
            province_rollup.values(),
            key=lambda x: (x["listing_count"], x["available_kg"]),
            reverse=True,
        )[:8]
    ]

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
            .where(Auction.status == "OPEN", Auction.closes_at > now)
            .order_by(Auction.closes_at.asc())
            .limit(6)
        )
    ).all()
    auctions_out = []
    for a, l in auction_rows:
        f = facts.get(l.id, {})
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
        (await db.execute(select(func.count(BuyerRequest.id)).where(BuyerRequest.status == "OPEN"))).scalar() or 0
    )

    return ok(
        {
            "operator": {
                "org_name_en": settings.org_name_en,
                "org_name_km": settings.org_name_km,
                "address": settings.address,
                "phone": settings.phone,
                "email": settings.email,
                "exchange_rate_khr": float(settings.exchange_rate_khr),
                "vat_rate_pct": float(settings.vat_rate_pct),
            },
            "stats": {
                "active_listings": len(all_listings),
                "available_listings": len(items),
                "verified_farms": verified_farms,
                "active_crops": len(crops_out),
                "provinces_covered": len(province_rollup),
                "open_auctions": len(auctions_out),
                "open_requests": open_requests,
            },
            "listings": items[:limit],
            "trending_provinces": trending_provinces,
            "crops": crops_out,
            "price_bulletins": bulletins_out,
            "auctions": auctions_out,
        }
    )
