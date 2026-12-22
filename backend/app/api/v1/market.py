"""M05 Produce listings and discovery; M06 Buyer demand and market prices."""
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
import hashlib
from typing import Any, Optional, Sequence
import uuid

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from pydantic import Field, ValidationError
from sqlalchemy import String, and_, case, cast, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.access import read_upload
from app.api.v1.farming import Empty, crops, farm_authority
from app.api.v1.harvest import current_readiness, pools
from app.core import clock
from app.core.act import Act, allow, invalid, mandate_invalid, unavailable
from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import CurrentUser, get_current_user
from app.core.exceptions import conflict, forbidden
from app.core.memo import remember
from app.core.rbac import REVIEWER_ROLES
from app.models.access import AlertTask, Organization
from app.models.farming import Crop, Farm, Mandate, Season
from app.models.harvest import Forecast, Lot, Readiness, SupplyPool
from app.models.market import (
    LISTING_TRANSITIONS, REQUEST_TRANSITIONS, BuyerRequest, Listing, ListingMedia, Match, PriceBulletin, PriceSample, Search, Watchlist,
)
from app.models.oversight import Score
from app.models.trade import Reservation
from app.services import alerts, capacity, watch
from app.services.capacity import available_for, my_farm_ids, physical_free_of
from app.services.common import assert_not_self_approval, assert_transition
from app.services.evidence import clean_photo
from app.services.prices import UNIT_KG, per_kg
from app.services.resource import Body, Currency, Edit, Measured, Money, Qty, Reason, Resource, add_labels, jsonable, next_doc_no, patch, serialize, utc
from app.services.storage_service import load_object, store_object

router = APIRouter()


# ================================================================ listing facts
async def listing_facts(db: AsyncSession, rows: Sequence[Listing]) -> dict[uuid.UUID, dict[str, Any]]:
    """Public harvest, place and availability facts shown with every listing."""
    if not rows:
        return {}
    joined = (await db.execute(
        select(SupplyPool, Season, Farm, Crop, Forecast).join(Season, Season.id == SupplyPool.season_id).join(Farm, Farm.id == Season.farm_id)
        .join(Crop, Crop.id == Season.crop_id).join(Forecast, Forecast.id == SupplyPool.forecast_id).where(SupplyPool.id.in_({r.pool_id for r in rows}))
    )).all()
    by_pool = {p.id: (p, s, f, c, fc) for p, s, f, c, fc in joined}
    ready = await current_readiness(db, [fc.id for *_, fc in by_pool.values()])
    free = await physical_free_of(db, [x[0] for x in by_pool.values()])
    facts = {}
    for r in rows:
        pool, _, farm, crop, fc = by_pool[r.pool_id]
        open_ = r.status == "PUBLISHED" and r.expires_at > clock.now()
        qty = Decimal(0) if pool.frozen or not open_ else min(pool.available, free[pool.id]) if r.mode == "READY" else pool.available
        # FR-040: growing, harvest-ready and physically available are separate states.
        stage = "AVAILABLE" if free[pool.id] > 0 else "READY" if fc.id in ready else "GROWING"
        facts[r.id] = {
            "available": qty, "stage": stage, "harvest_from": fc.start_on, "harvest_to": fc.end_on, "forecast_revision": fc.revision,
            "ready_on": ready[fc.id].available_on if fc.id in ready else None, "province": farm.province, "commune": farm.commune,
            "public_area": farm.public_area, "farm_name": farm.display_name, "farm_verified": farm.verified, "farm_id": farm.id,
            "crop_name_en": crop.name_en, "crop_name_km": crop.name_km, "variety": crop.variety, "unit": crop.base_unit,
            "grade_label": crop.grade_scheme.get(r.grade), "forecast_id": fc.id, "pool_revision": pool.revision,
        }
    return facts


# ================================================================ listings
async def listing_view(a: Act, rows: Sequence[Listing]) -> list[dict[str, Any]]:
    facts = await listing_facts(a.db, rows)
    photos: dict[uuid.UUID, list[dict[str, Any]]] = {}
    if rows:
        for m in (await a.db.execute(select(ListingMedia).where(ListingMedia.listing_id.in_([r.id for r in rows]), ListingMedia.visibility == "PUBLIC").order_by(ListingMedia.taken_on.desc()))).scalars().all():
            photos.setdefault(m.listing_id, []).append({"id": str(m.id), "caption": m.caption, "taken_on": str(m.taken_on)})
    rating = {s.organization_id: s for s in (await a.db.execute(select(Score).where(Score.organization_id.in_({r.seller_id for r in rows}), Score.eligible_count > 0))).scalars().all()} if rows else {}
    out = []
    for r in rows:
        d = serialize(r, () if a.is_staff or r.seller_id == a.org_id else ("mandate_id", "created_by", "updated_by"))
        d.update(jsonable(facts[r.id]))
        d["photos"] = photos.get(r.id, [])
        d["is_mine"] = r.seller_id == a.org_id
        s = rating.get(r.seller_id)  # an unrated seller shows no stars, not zero (FR-113)
        d["seller_stars"], d["seller_reviews"] = (f"{s.average:.2f}" if s.average is not None else None, s.eligible_count) if s else (None, 0)
        out.append(d)
    return await add_labels(a.db, out)


def listing_scope(a: Act):
    """Published supply, own listings, and listings behind the caller's own trades (FR-043)."""
    if a.is_staff:
        return None
    traded = select(Reservation.listing_id).where(Reservation.buyer_id == a.org_id)
    return or_(Listing.status == "PUBLISHED", Listing.seller_id == a.org_id, Listing.id.in_(traded),
               Listing.pool_id.in_(select(SupplyPool.id).join(Season, Season.id == SupplyPool.season_id).where(Season.farm_id.in_(select(Farm.id).where(Farm.organization_id == a.org_id)))))


listings = Resource(router, "/listings", Listing, "listings", ("API-MKT-001", "API-MKT-003", "API-MKT-007"), listing_scope, listing_view,
                    search=(Listing.doc_no, Listing.headline), filters=("status", "seller_id", "crop_id", "pool_id", "mode", "grade"), sort=("rate", "expires_at", "doc_no"))


class Terms(Body):
    fulfillment: list[str] = Field(default=["PICKUP"], min_length=1, max_length=2)
    notes: Optional[str] = Field(default=None, max_length=1000)


class ListingNew(Measured):
    QUANTITIES, PRICES = ("minimum", "step"), ("rate",)

    pool_id: uuid.UUID
    headline: str = Field(min_length=3, max_length=200)
    mode: str = Field(default="FORWARD", pattern="^(FORWARD|READY)$")
    minimum: Qty
    step: Qty
    rate: Money
    currency: Currency = "USD"
    expires_at: datetime
    grade: str = Field(min_length=1, max_length=20)
    terms: Terms = Terms()


class ListingEdit(Measured, Edit):
    QUANTITIES, PRICES = ("minimum", "step"), ("rate",)

    headline: Optional[str] = Field(default=None, min_length=3, max_length=200)
    mode: Optional[str] = Field(default=None, pattern="^(FORWARD|READY)$")
    minimum: Optional[Qty] = None
    step: Optional[Qty] = None
    rate: Optional[Money] = None
    currency: Optional[Currency] = None
    expires_at: Optional[datetime] = None
    grade: Optional[str] = Field(default=None, min_length=1, max_length=20)
    terms: Optional[Terms] = None


async def _check_listing(a: Act, r: Listing) -> None:
    crop = await a.find(Crop, r.crop_id)
    if r.grade not in crop.grade_scheme:
        raise invalid("INVALID_GRADE", f"Use one of: {', '.join(crop.grade_scheme)}", "ចំណាត់ថ្នាក់មិនត្រឹមត្រូវ")
    if r.expires_at <= clock.now():
        raise invalid("INVALID_EXPIRY", "The listing must expire in the future", "ថ្ងៃផុតកំណត់ត្រូវនៅអនាគត")
    if set(r.terms.get("fulfillment", [])) - {"PICKUP", "DELIVERY"}:
        raise invalid("INVALID_FULFILLMENT", "Use PICKUP or DELIVERY", "សូមជ្រើស PICKUP ឬ DELIVERY")


@router.post("/listings", status_code=201, tags=["listings"])
async def create_listing(body: ListingNew, a: Act = allow("listings", "create")):
    """API-MKT-002. A cooperative lists under its active mandate and shares the farm's pool (FR-027)."""
    mine = a.trader()
    pool = (await a.db.execute(select(SupplyPool).where(SupplyPool.id == body.pool_id))).scalar_one_or_none()
    season = await a.find(Season, pool.season_id) if pool else None
    if season is None:
        raise unavailable()
    mandate = await farm_authority(a, await a.find(Farm, season.farm_id), season.crop_id)
    if season.status == "CLOSED":
        raise conflict("INVALID_STATE", "The season is closed", "រដូវនេះបានបិទហើយ")
    data = body.model_dump()
    data["expires_at"] = utc(body.expires_at)
    r = Listing(doc_no=await next_doc_no(a.db, "LST"), status="DRAFT", seller_id=mine, mandate_id=mandate.id if mandate else None, crop_id=season.crop_id, created_by=a.cu.id, **data)
    await _check_listing(a, r)
    a.db.add(r)
    return await listings.done(a, r, "CREATE")


@router.patch("/listings/{id}", tags=["listings"])
async def edit_listing(id: uuid.UUID, body: ListingEdit, a: Act = allow("listings", "update")):
    """API-MKT-004. Pause a published listing before changing it; holds and orders keep their frozen terms."""
    r = await listings.lock(a, id)
    a.party(r.seller_id, message="Only the seller may edit this listing")
    if r.status not in ("DRAFT", "PAUSED"):
        raise conflict("INVALID_STATE", "Pause the listing before editing it", "សូមផ្អាកការលក់មុនពេលកែប្រែ")
    if any(v is None for v in body.model_dump(exclude_unset=True).values()):
        raise invalid("VALUE_REQUIRED", "Fields cannot be empty")
    patch(r, body)
    r.revision += 1
    await _check_listing(a, r)
    return await listings.done(a, r, "UPDATE", revision=r.revision)


@router.post("/listings/{id}/publish", tags=["listings"])
async def publish_listing(id: uuid.UUID, body: Empty, a: Act = allow("listings", "manage")):
    """API-MKT-005 / FR-035. Also resumes a paused listing."""
    a.trader()
    r = await listings.lock(a, id)
    a.party(r.seller_id, message="Only the seller may publish this listing")
    assert_transition(LISTING_TRANSITIONS, r.status, "PUBLISHED", "Listing")
    await _check_listing(a, r)
    if a.cu.org.verified_at is None:
        raise conflict("VERIFICATION_REQUIRED", "The seller verification is missing or expired", "ការផ្ទៀងផ្ទាត់អ្នកលក់បានផុតកំណត់")
    await capacity.check_mandate(a.db, r)
    pool = await a.find(SupplyPool, r.pool_id)
    season = await a.find(Season, pool.season_id)
    farm = await a.find(Farm, season.farm_id)
    if farm.published_at is None:
        raise conflict("FARM_NOT_PUBLISHED", "Publish the farm profile first", "សូមផ្សព្វផ្សាយកសិដ្ឋានជាមុន")
    if season.status == "CLOSED":
        raise conflict("INVALID_STATE", "The season is closed", "រដូវនេះបានបិទហើយ")
    first = r.published_at is None
    r.status, r.published_at = "PUBLISHED", r.published_at or clock.now()
    await a.db.flush()
    await watch.announce_listing(a.db, r)
    return await listings.done(a, r, "PUBLISH" if first else "RESUME")


@router.post("/listings/{id}/pause", tags=["listings"])
async def pause_listing(id: uuid.UUID, body: Empty, a: Act = allow("listings", "manage")):
    """API-MKT-006 / FR-036: new holds stop; confirmed commitments are untouched. Moderators may also pause."""
    r = await listings.lock(a, id)
    if a.cu.role_code not in REVIEWER_ROLES:
        a.party(r.seller_id, message="Only the seller may pause this listing")
    assert_transition(LISTING_TRANSITIONS, r.status, "PAUSED", "Listing")
    r.status = "PAUSED"
    return await listings.done(a, r, "PAUSE", reason=body.note)


# ================================================================ listing media
async def media_view(a: Act, rows: Sequence[ListingMedia]) -> list[dict[str, Any]]:
    return await add_labels(a.db, [serialize(m, ("object_ref", "storage_backend")) for m in rows])


media = Resource(router, "/listing-media", ListingMedia, "listings", ("API-MKT-008", "API-MKT-009", "API-MKT-012"),
                 lambda a: None if a.is_staff else or_(ListingMedia.listing_id.in_(select(Listing.id).where(Listing.seller_id == a.org_id)),
                                                       and_(ListingMedia.visibility == "PUBLIC", ListingMedia.listing_id.in_(select(Listing.id).where(Listing.status == "PUBLISHED")))),
                 media_view, search=(ListingMedia.caption,), filters=("listing_id", "visibility"), sort=("taken_on",))


@router.post("/listing-media/upload", tags=["listing-media"])
async def upload_media(listing_id: uuid.UUID = Form(...), taken_on: date = Form(...), caption: str = Form(..., min_length=2, max_length=180),
                       file: UploadFile = File(...), a: Act = allow("listings", "manage")):
    """API-MKT-011 / FR-037: the observation date is part of the public label."""
    r = await listings.lock(a, listing_id)
    a.party(r.seller_id, message="Only the seller may add photos")
    if taken_on > clock.today():
        raise invalid("INVALID_DATE", "The photo date cannot be in the future", "កាលបរិច្ឆេទរូបភាពមិនអាចនៅអនាគត")
    data = clean_photo(await read_upload(file, images_only=True), file.content_type or "")
    key = f"listing/{uuid.uuid4().hex}"
    backend = await store_object(key, data, file.content_type or "")
    m = ListingMedia(listing_id=r.id, object_ref=key, checksum=hashlib.sha256(data).hexdigest(), caption=f"{caption} ({taken_on.isoformat()})", taken_on=taken_on,
                     content_type=file.content_type or "", storage_backend=backend, created_by=a.cu.id)
    a.db.add(m)
    return await media.done(a, m, "UPLOAD")


class Remove(Body):
    reason: Reason


@router.post("/listing-media/{id}/remove", tags=["listing-media"])
async def remove_media(id: uuid.UUID, body: Remove, a: Act = allow("listings", "manage")):
    """API-MKT-010 / FR-038: seller or moderator."""
    m = await media.lock(a, id)
    if a.cu.role_code not in REVIEWER_ROLES:
        a.party((await a.find(Listing, m.listing_id)).seller_id, message="Only the seller or a moderator may remove photos")
    if m.visibility == "REMOVED":
        raise conflict("INVALID_STATE", "The photo is already removed", "រូបភាពនេះបានដកចេញរួចហើយ")
    m.visibility = "REMOVED"
    return await media.done(a, m, "REMOVE", reason=body.reason)


@router.get("/media/{id}", tags=["listing-media"])
async def media_file(id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Public image delivery. Every request checks visibility, so an old link stops at once (FR-038)."""
    m = (await db.execute(select(ListingMedia).join(Listing, Listing.id == ListingMedia.listing_id).where(ListingMedia.id == id, ListingMedia.visibility == "PUBLIC", Listing.status != "DRAFT"))).scalar_one_or_none()
    data = await load_object(m.object_ref, m.storage_backend) if m else None
    if data is None:
        raise unavailable()
    return Response(data, media_type=m.content_type, headers={"Cache-Control": "no-cache", "X-Content-Type-Options": "nosniff"})


# ================================================================ searches
class Filters(Body):
    crop_id: Optional[uuid.UUID] = None
    crop: Optional[str] = Field(default=None, max_length=120)
    province: Optional[str] = Field(default=None, max_length=80)
    quantity: Optional[Qty] = None
    harvest_from: Optional[date] = None
    harvest_to: Optional[date] = None
    max_price: Optional[Money] = None
    currency: Optional[Currency] = None
    grade: Optional[str] = Field(default=None, max_length=20)
    fulfillment: Optional[str] = Field(default=None, pattern="^(PICKUP|DELIVERY)$")
    stage: Optional[str] = Field(default=None, pattern="^(GROWING|READY|AVAILABLE)$")


SORT = "^(price|-price|harvest|-available|newest)$"


class RunSearch(Body):
    filters: Filters = Filters()
    sort_order: str = Field(default="harvest", pattern=SORT)
    limit: int = Field(default=50, ge=1, le=100)


class Refine(Body):
    filters: Filters
    sort_order: Optional[str] = Field(default=None, pattern=SORT)
    limit: int = Field(default=50, ge=1, le=100)


SEARCH_MAX = 200  # a page shows 100 at most. Up to here PostgreSQL walks an index; asking for more makes it read every pool


def open_supply() -> tuple[Any, Any, Any, list[Any]]:
    """What may be offered now: (unpromised quantity, free stock, sellable quantity, conditions). Needs `supply_source`."""
    taken = SupplyPool.held + SupplyPool.committed + SupplyPool.consumed + SupplyPool.blocked
    open_ = SupplyPool.cap - taken
    stock = select(func.coalesce(func.sum(Lot.usable), 0)).where(Lot.pool_id == SupplyPool.id, Lot.state == "RELEASED").correlate(SupplyPool).scalar_subquery() - taken
    sellable = case((and_(Listing.mode == "READY", stock < open_), stock), else_=open_)
    return open_, stock, sellable, [Listing.status == "PUBLISHED", Listing.expires_at > clock.now(), SupplyPool.frozen.is_(False), Organization.active.is_(True)]


def supply_source(*what: Any) -> Any:
    return select(*what).select_from(Listing).join(SupplyPool, SupplyPool.id == Listing.pool_id).join(Organization, Organization.id == Listing.seller_id)


def stage_rules(stage: str, stock: Any) -> list[Any]:
    ready = select(Readiness.id).where(Readiness.forecast_id == SupplyPool.forecast_id, Readiness.confirmed_at.is_not(None), Readiness.withdrawn_at.is_(None)).correlate(SupplyPool).exists()
    return [stock > 0] if stage == "AVAILABLE" else [stock <= 0, ready if stage == "READY" else ~ready]


async def find_supply(a: Act, f: Filters, sort_order: str, limit: int) -> tuple[list[dict[str, Any]], int]:
    """FR-039 / FR-043: only listings with sellable quantity. The database applies every filter, so no match is lost (NFR-02)."""
    open_, stock, sellable, rules = open_supply()
    if f.quantity is None:
        rules += [open_ >= Listing.minimum, or_(Listing.mode != "READY", stock >= Listing.minimum)]
    else:  # covers the minimum too. Saying it twice makes PostgreSQL expect few matches and read every pool.
        rules += [Listing.minimum <= f.quantity, sellable >= f.quantity]
    if f.crop_id:
        rules.append(Listing.crop_id == f.crop_id)
    if f.crop:
        like = f"%{f.crop}%"
        rules.append(Listing.crop_id.in_(select(Crop.id).where(or_(Crop.name_en.ilike(like), Crop.name_km.ilike(like), Crop.variety.ilike(like)))))
    if f.grade:
        rules.append(Listing.grade == f.grade)
    if f.currency:
        rules.append(Listing.currency == f.currency)
    if f.max_price is not None:
        if not f.currency:
            raise invalid("CURRENCY_REQUIRED", "Choose a currency for the price limit", "សូមជ្រើសរូបិយប័ណ្ណសម្រាប់តម្លៃអតិបរមា")
        rules.append(Listing.rate <= f.max_price)
    if f.stage:
        rules += stage_rules(f.stage, stock)
    if f.fulfillment:
        rules.append(cast(Listing.terms, String).like(f'%"{f.fulfillment}"%'))

    def place_and_time(province: Any, first: Any, last: Any) -> list[Any]:
        out = [province == f.province] if f.province else []
        out += [last >= f.harvest_from] if f.harvest_from else []
        return out + ([first <= f.harvest_to] if f.harvest_to else [])

    order = {"price": Listing.rate.asc(), "-price": Listing.rate.desc(), "newest": Listing.published_at.desc(), "-available": sellable.desc()}.get(sort_order, Listing.search_from.asc())

    async def ranked() -> list[uuid.UUID]:
        stmt = supply_source(Listing.id).where(*rules, *place_and_time(Listing.search_province, Listing.search_from, Listing.search_to))
        return list((await a.db.execute(stmt.order_by(order, Listing.id).limit(SEARCH_MAX))).scalars().all())

    async def still_valid(ids: list[uuid.UUID]) -> dict[uuid.UUID, Listing]:
        stmt = (supply_source(Listing).join(Season, Season.id == SupplyPool.season_id).join(Farm, Farm.id == Season.farm_id).join(Forecast, Forecast.id == SupplyPool.forecast_id)
                .where(Listing.id.in_(ids), *rules, *place_and_time(Farm.province, Forecast.start_on, Forecast.end_on)))
        return {r.id: r for r in (await a.db.execute(stmt)).scalars().all()}

    ids = await remember(("search", sort_order, f.model_dump_json()), ranked)
    # The order may be a few seconds old. Every condition is checked again on the rows that are shown.
    live = await still_valid(ids[:limit + 20]) if ids else {}
    return await listing_view(a, [live[i] for i in ids if i in live][:limit]), len(ids)


searches = Resource(router, "/searches", Search, "listings", ("API-MKT-013", "API-MKT-014", "API-MKT-017"),
                    lambda a: None if a.cu.role_code == "SUPER_ADMIN" else Search.created_by == a.cu.id, sort=("searched_at",), default_sort="-searched_at")


async def _finish_search(a: Act, s: Search, f: Filters, limit: int, action: str) -> dict[str, Any]:
    found, total = await find_supply(a, f, s.sort_order, limit)
    s.filters, s.result_count, s.searched_at = jsonable(f.model_dump(exclude_none=True)), total, clock.now()
    return await searches.done(a, s, action, extra={"results": found})


@router.post("/searches/run", tags=["searches"])
async def run_search(body: RunSearch, a: Act = allow("listings", "manage")):
    """API-MKT-016 / FR-039"""
    s = Search(buyer_id=a.org_id, sort_order=body.sort_order, filters={}, result_count=0, searched_at=clock.now(), created_by=a.cu.id)
    a.db.add(s)
    return await _finish_search(a, s, body.filters, body.limit, "RUN")


@router.post("/searches/{id}/refine", tags=["searches"])
async def refine_search(id: uuid.UUID, body: Refine, a: Act = allow("listings", "manage")):
    """API-MKT-015 / FR-040: the given filters are merged into the saved ones; null clears one."""
    s = await searches.lock(a, id)
    merged = {**s.filters, **body.filters.model_dump(exclude_unset=True)}
    try:
        f = Filters.model_validate({k: v for k, v in merged.items() if v is not None})
    except ValidationError:
        raise invalid("INVALID_FILTER", "The saved filters are not valid")
    s.sort_order = body.sort_order or s.sort_order
    return await _finish_search(a, s, f, body.limit, "REFINE")


# ================================================================ watchlists
watchlists = Resource(router, "/watchlists", Watchlist, "listings", ("API-MKT-018", "API-MKT-020", "API-MKT-024"),
                      lambda a: None if a.cu.role_code == "SUPER_ADMIN" else Watchlist.user_id == a.cu.id, filters=("crop_id", "subscribed"), sort=("earliest", "latest"))


class WatchNew(Body):
    crop_id: uuid.UUID
    area: list[str] = Field(default_factory=list, max_length=25)
    earliest: date
    latest: date
    min_qty: Qty
    max_price: Optional[Money] = None
    currency: Currency = "USD"


class WatchEdit(Edit):
    area: Optional[list[str]] = Field(default=None, max_length=25)
    earliest: Optional[date] = None
    latest: Optional[date] = None
    min_qty: Optional[Qty] = None
    max_price: Optional[Money] = None
    currency: Optional[Currency] = None


@router.post("/watchlists", status_code=201, tags=["watchlists"])
async def create_watch(body: WatchNew, a: Act = allow("listings", "create")):
    """API-MKT-019 / FR-041"""
    await crops.visible(a, body.crop_id)
    if body.latest < body.earliest:
        raise invalid("INVALID_WINDOW", "The latest date must follow the earliest date", "ថ្ងៃចុងក្រោយត្រូវនៅក្រោយថ្ងៃដំបូង")
    w = Watchlist(**body.model_dump(), user_id=a.cu.id, created_by=a.cu.id)
    a.db.add(w)
    return await watchlists.done(a, w, "CREATE")


@router.patch("/watchlists/{id}", tags=["watchlists"])
async def edit_watch(id: uuid.UUID, body: WatchEdit, a: Act = allow("listings", "create")):
    """API-MKT-021. Own criteria: the create grant is enough because buyers hold no U on MKT (SRS 16.2)."""
    w = await watchlists.lock(a, id)
    if any(v is None for k, v in body.model_dump(exclude_unset=True).items() if k != "max_price"):
        raise invalid("VALUE_REQUIRED", "Fields cannot be empty")
    patch(w, body)
    if w.latest < w.earliest:
        raise invalid("INVALID_WINDOW", "The latest date must follow the earliest date")
    return await watchlists.done(a, w, "UPDATE")


@router.post("/watchlists/{id}/subscribe", tags=["watchlists"])
async def subscribe(id: uuid.UUID, body: Empty, a: Act = allow("listings", "manage")):
    """API-MKT-022 / FR-041"""
    w = await watchlists.lock(a, id)
    if w.subscribed:
        raise conflict("INVALID_STATE", "Alerts are already on", "ការជូនដំណឹងបានបើករួចហើយ")
    w.subscribed = True
    return await watchlists.done(a, w, "SUBSCRIBE")


@router.post("/watchlists/{id}/unsubscribe", tags=["watchlists"])
async def unsubscribe(id: uuid.UUID, body: Empty, a: Act = allow("listings", "manage")):
    """API-MKT-023 / FR-042: queued optional alerts are cancelled too."""
    w = await watchlists.lock(a, id)
    if not w.subscribed:
        raise conflict("INVALID_STATE", "Alerts are already off", "ការជូនដំណឹងបានបិទរួចហើយ")
    w.subscribed = False
    n = await alerts.cancel(a.db, AlertTask.watchlist_id == w.id, AlertTask.optional.is_(True))
    return await watchlists.done(a, w, "UNSUBSCRIBE", extra={"cancelled_alerts": n})


# ================================================================ requests
requests = Resource(router, "/requests", BuyerRequest, "demand", ("API-SRC-001", "API-SRC-003", "API-SRC-007"),
                    lambda a: None if a.is_staff else or_(BuyerRequest.buyer_id == a.org_id, BuyerRequest.status == "PUBLISHED"),
                    search=(BuyerRequest.doc_no, BuyerRequest.location), filters=("status", "crop_id", "buyer_id", "grade"), sort=("required_on", "quantity", "doc_no"))


class RequestNew(Measured):
    PRICES = ("budget",)

    crop_id: uuid.UUID
    grade: str = Field(min_length=1, max_length=20)
    quantity: Qty
    required_on: date
    location: str = Field(min_length=2, max_length=150)
    budget: Optional[Money] = None
    currency: Currency = "USD"


class RequestEdit(Measured, Edit):
    PRICES = ("budget",)

    grade: Optional[str] = Field(default=None, min_length=1, max_length=20)
    quantity: Optional[Qty] = None
    required_on: Optional[date] = None
    location: Optional[str] = Field(default=None, min_length=2, max_length=150)
    budget: Optional[Money] = None
    currency: Optional[Currency] = None


async def _check_request(a: Act, r: BuyerRequest) -> None:
    crop = await a.find(Crop, r.crop_id)
    if r.grade not in crop.grade_scheme:
        raise invalid("INVALID_GRADE", f"Use one of: {', '.join(crop.grade_scheme)}", "ចំណាត់ថ្នាក់មិនត្រឹមត្រូវ")
    if r.required_on < clock.today():
        raise invalid("INVALID_DATE", "The required date has passed", "កាលបរិច្ឆេទត្រូវការបានកន្លងផុត")


@router.post("/requests", status_code=201, tags=["requests"])
async def create_request(body: RequestNew, a: Act = allow("demand", "create")):
    """API-SRC-002 / FR-044"""
    mine = a.trader()
    await crops.visible(a, body.crop_id)
    r = BuyerRequest(doc_no=await next_doc_no(a.db, "REQ"), status="DRAFT", buyer_id=mine, created_by=a.cu.id, **body.model_dump())
    await _check_request(a, r)
    a.db.add(r)
    return await requests.done(a, r, "CREATE")


@router.patch("/requests/{id}", tags=["requests"])
async def edit_request(id: uuid.UUID, body: RequestEdit, a: Act = allow("demand", "update")):
    """API-SRC-004"""
    r = await requests.lock(a, id)
    a.party(r.buyer_id)
    if r.status != "DRAFT":
        raise conflict("INVALID_STATE", "Only a draft can be edited", "អាចកែបានតែសេចក្តីព្រាងប៉ុណ្ណោះ")
    if any(v is None for k, v in body.model_dump(exclude_unset=True).items() if k != "budget"):
        raise invalid("VALUE_REQUIRED", "Fields cannot be empty")
    patch(r, body)
    await _check_request(a, r)
    return await requests.done(a, r, "UPDATE")


@router.post("/requests/{id}/publish", tags=["requests"])
async def publish_request(id: uuid.UUID, body: Empty, a: Act = allow("demand", "manage")):
    """API-SRC-005 / FR-044"""
    a.trader()
    r = await requests.lock(a, id)
    a.party(r.buyer_id)
    assert_transition(REQUEST_TRANSITIONS, r.status, "PUBLISHED", "Request")
    await _check_request(a, r)
    r.status = "PUBLISHED"
    return await requests.done(a, r, "PUBLISH")


@router.post("/requests/{id}/close", tags=["requests"])
async def close_request(id: uuid.UUID, body: Empty, a: Act = allow("demand", "manage")):
    """API-SRC-006 / FR-045"""
    r = await requests.lock(a, id)
    a.party(r.buyer_id)
    assert_transition(REQUEST_TRANSITIONS, r.status, "CLOSED", "Request")
    r.status = "CLOSED"
    return await requests.done(a, r, "CLOSE", reason=body.note)


# ================================================================ matches
async def match_view(a: Act, rows: Sequence[Match]) -> list[dict[str, Any]]:
    return await add_labels(a.db, [serialize(m) for m in rows])


matches = Resource(router, "/matches", Match, "demand", ("API-SRC-008", "API-SRC-009", "API-SRC-012"),
                   lambda a: [Match.dismissed_at.is_(None)] + ([] if a.is_staff else [Match.request_id.in_(select(BuyerRequest.id).where(BuyerRequest.buyer_id == a.org_id))]),
                   match_view, filters=("request_id", "listing_id"), sort=("score", "matched_at"), default_sort="-score")


class GenerateMatches(Body):
    request_id: uuid.UUID


@router.post("/matches/generate", tags=["matches"])
async def generate_matches(body: GenerateMatches, a: Act = allow("demand", "manage")):
    """API-SRC-011 / FR-046: every match states product, coverage and timing. Dismissed ones stay hidden (FR-047)."""
    r = await requests.lock(a, body.request_id)
    if not a.is_staff:
        a.party(r.buyer_id)
    if r.status != "PUBLISHED":
        raise conflict("REQUEST_CLOSED", "Publish the request first; a closed request takes no matches", "សំណើនេះមិនទទួលការផ្គូផ្គងទេ")
    known = {m.listing_id: m for m in (await a.db.execute(select(Match).where(Match.request_id == r.id))).scalars().all()}
    rows = (await a.db.execute(select(Listing).where(Listing.crop_id == r.crop_id, Listing.status == "PUBLISHED", Listing.expires_at > clock.now(), Listing.seller_id != r.buyer_id))).scalars().all()
    facts = await listing_facts(a.db, rows)
    need = r.quantity - r.filled_quantity
    kept: list[Match] = []
    for x in rows:
        f = facts[x.id]
        m = known.get(x.id)
        if f["available"] < x.minimum or f["available"] <= 0 or x.minimum > need or (m is not None and m.dismissed_at):
            if m is not None and not m.dismissed_at:
                await a.db.delete(m)
            continue
        coverage = min(Decimal(1), f["available"] / need)
        gap = 0 if f["harvest_from"] <= r.required_on <= f["harvest_to"] else min(abs((f["harvest_from"] - r.required_on).days), abs((f["harvest_to"] - r.required_on).days))
        timing = "IN_WINDOW" if gap == 0 else "BEFORE" if f["harvest_to"] < r.required_on else "AFTER"
        same_grade = x.grade == r.grade
        in_budget = None if r.budget is None or r.currency != x.currency else x.rate <= r.budget
        score = (Decimal("0.3") * (1 if same_grade else Decimal("0.4")) + Decimal("0.4") * coverage + Decimal("0.3") * max(Decimal(0), 1 - Decimal(gap) / 30)).quantize(Decimal("0.0001"))
        reasons = {
            "product": {"crop": f"{f['crop_name_en']} {f['variety']}", "grade": x.grade, "grade_match": same_grade},
            "coverage": {"state": "FULL" if coverage == 1 else "PARTIAL", "percent": jsonable((coverage * 100).quantize(Decimal("0.1"))), "available": jsonable(f["available"])},
            "timing": {"state": timing, "days_apart": gap, "harvest_from": str(f["harvest_from"]), "harvest_to": str(f["harvest_to"])},
            "price": {"rate": jsonable(x.rate), "currency": x.currency, "within_budget": in_budget},
        }
        if m is None:
            m = Match(request_id=r.id, listing_id=x.id, reasons=reasons, score=score, matched_at=clock.now(), created_by=a.cu.id)
            a.db.add(m)
        else:
            m.reasons, m.score, m.matched_at = reasons, score, clock.now()
        kept.append(m)
    await a.audit("MATCH", r, matches=len(kept))
    await a.db.commit()
    kept.sort(key=lambda m: m.score, reverse=True)
    return {"success": True, "data": await match_view(a, kept), "meta": {"page": 1, "page_size": len(kept), "total": len(kept)}}


@router.post("/matches/{id}/dismiss", tags=["matches"])
async def dismiss_match(id: uuid.UUID, body: Empty, a: Act = allow("demand", "manage")):
    """API-SRC-010 / FR-047"""
    m = await matches.lock(a, id)
    a.party((await a.find(BuyerRequest, m.request_id)).buyer_id)
    m.dismissed_at = clock.now()
    return await matches.done(a, m, "DISMISS", reason=body.note)


# ================================================================ price samples
async def sample_view(a: Act, rows: Sequence[PriceSample]) -> list[dict[str, Any]]:
    return await add_labels(a.db, [{**serialize(s), "per_kg": jsonable(per_kg(s)), "comparable": per_kg(s) is not None} for s in rows])


samples = Resource(router, "/price-samples", PriceSample, "demand", ("API-SRC-013", "API-SRC-015", "API-SRC-019"),
                   lambda a: None if a.is_staff else or_(PriceSample.created_by == a.cu.id, PriceSample.review_state == "APPROVED"), sample_view,
                   search=(PriceSample.market, PriceSample.source, PriceSample.area), filters=("review_state", "crop_id", "area", "grade", "currency"), sort=("observed_on", "amount"))


class SampleNew(Body):
    crop_id: uuid.UUID
    area: str = Field(min_length=2, max_length=80)
    market: str = Field(min_length=2, max_length=120)
    grade: str = Field(min_length=1, max_length=20)
    unit: str = Field(default="kg", min_length=1, max_length=20)
    currency: Currency = "USD"
    amount: Money
    observed_on: date
    source: str = Field(min_length=2, max_length=150)


class SampleEdit(Edit):
    area: Optional[str] = Field(default=None, min_length=2, max_length=80)
    market: Optional[str] = Field(default=None, min_length=2, max_length=120)
    grade: Optional[str] = Field(default=None, min_length=1, max_length=20)
    unit: Optional[str] = Field(default=None, min_length=1, max_length=20)
    currency: Optional[Currency] = None
    amount: Optional[Money] = None
    observed_on: Optional[date] = None
    source: Optional[str] = Field(default=None, min_length=2, max_length=150)


class ReviewSample(Body):
    decision: str = Field(default="APPROVE", pattern="^(APPROVE|REJECT)$")
    conversion_factor: Optional[Qty] = None  # verified kg in one quoted unit
    note: Optional[str] = Field(default=None, max_length=500)


async def _check_sample(a: Act, s: PriceSample) -> None:
    crop = await crops.visible(a, s.crop_id)
    if s.grade not in crop.grade_scheme:
        raise invalid("INVALID_GRADE", f"Use one of: {', '.join(crop.grade_scheme)}", "ចំណាត់ថ្នាក់មិនត្រឹមត្រូវ")
    if s.observed_on > clock.today():
        raise invalid("INVALID_DATE", "The observation date cannot be in the future", "កាលបរិច្ឆេទសង្កេតមិនអាចនៅអនាគត")


@router.post("/price-samples", status_code=201, tags=["price-samples"])
async def create_sample(body: SampleNew, a: Act = allow("demand", "create")):
    """API-SRC-014 / FR-048"""
    s = PriceSample(**body.model_dump(), created_by=a.cu.id)
    await _check_sample(a, s)
    a.db.add(s)
    return await samples.done(a, s, "CREATE")


async def _own_draft(a: Act, id: uuid.UUID) -> PriceSample:
    s = await samples.lock(a, id)
    if s.created_by != a.cu.id:
        raise forbidden("Only the contributor may change this observation")
    if s.review_state != "DRAFT":
        raise conflict("INVALID_STATE", "Only a draft can be changed", "អាចកែបានតែសេចក្តីព្រាងប៉ុណ្ណោះ")
    return s


@router.patch("/price-samples/{id}", tags=["price-samples"])
async def edit_sample(id: uuid.UUID, body: SampleEdit, a: Act = allow("demand", "update")):
    """API-SRC-016"""
    s = await _own_draft(a, id)
    if any(v is None for v in body.model_dump(exclude_unset=True).values()):
        raise invalid("VALUE_REQUIRED", "Fields cannot be empty")
    patch(s, body)
    await _check_sample(a, s)
    return await samples.done(a, s, "UPDATE")


@router.post("/price-samples/{id}/submit", tags=["price-samples"])
async def submit_sample(id: uuid.UUID, body: Empty, a: Act = allow("demand", "manage")):
    """API-SRC-017"""
    s = await _own_draft(a, id)
    s.review_state = "SUBMITTED"
    return await samples.done(a, s, "SUBMIT", review_state=s.review_state)


@router.post("/price-samples/{id}/approve", tags=["price-samples"])
async def review_sample(id: uuid.UUID, body: ReviewSample, a: Act = allow("demand", "manage")):
    """API-SRC-018 / FR-049: an assigned moderator who did not contribute the value."""
    if a.cu.role_code not in REVIEWER_ROLES:
        raise forbidden("Only a marketplace moderator may review prices")
    s = await samples.lock(a, id)
    assert_not_self_approval(s.created_by, a.cu.id)
    if s.review_state != "SUBMITTED":
        raise conflict("INVALID_STATE", "Only a submitted observation can be reviewed", "អាចពិនិត្យបានតែការសង្កេតដែលបានដាក់ស្នើ")
    if body.decision == "REJECT" and not body.note:
        raise invalid("REASON_REQUIRED", "Enter a reason for the rejection", "សូមបញ្ចូលមូលហេតុនៃការបដិសេធ")
    s.review_state = "APPROVED" if body.decision == "APPROVE" else "REJECTED"
    s.verified_by, s.review_note = a.cu.id, body.note
    if body.conversion_factor is not None and s.unit.lower() not in UNIT_KG:
        s.conversion_factor = body.conversion_factor
    return await samples.done(a, s, body.decision, reason=body.note, review_state=s.review_state)


# ================================================================ price bulletins
def bulletin_state(b: PriceBulletin) -> str:
    """FR-051: evidence quality is stated, never implied."""
    if b.median is None:
        return "INSUFFICIENT"
    return "STALE" if clock.today() - b.period_on > timedelta(days=get_settings().PRICE_STALE_DAYS) else "CURRENT"


async def bulletin_view(a: Act, rows: Sequence[PriceBulletin]) -> list[dict[str, Any]]:
    return await add_labels(a.db, [{**serialize(b), "evidence": bulletin_state(b), "minimum_samples": get_settings().PRICE_MIN_SAMPLES} for b in rows])


bulletins = Resource(router, "/price-bulletins", PriceBulletin, "demand", ("API-SRC-020", "API-SRC-021", "API-SRC-024"),
                     lambda a: None if a.is_staff else PriceBulletin.published_at.is_not(None), bulletin_view,
                     search=(PriceBulletin.area,), filters=("crop_id", "area", "grade", "currency"), sort=("period_on",), default_sort="-period_on")


class GenerateBulletin(Body):
    crop_id: uuid.UUID
    area: str = Field(min_length=2, max_length=80)
    grade: str = Field(min_length=1, max_length=20)
    currency: Currency = "USD"
    period_on: Optional[date] = None


def median_of(values: list[Decimal]) -> Decimal:
    v = sorted(values)
    mid = len(v) // 2
    m = v[mid] if len(v) % 2 else (v[mid - 1] + v[mid]) / 2
    return m.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def _publisher(a: Act) -> None:
    if a.cu.role_code not in (*REVIEWER_ROLES, "SERVICE_WORKER"):
        raise forbidden("Only a marketplace moderator may issue price bulletins")


@router.post("/price-bulletins/generate", tags=["price-bulletins"])
async def generate_bulletin(body: GenerateBulletin, a: Act = allow("demand", "manage")):
    """API-SRC-023 / FR-050: median of approved, comparable values observed in the period."""
    _publisher(a)
    period = body.period_on or clock.today()
    if period > clock.today():
        raise invalid("INVALID_DATE", "The period cannot be in the future", "កាលបរិច្ឆេទមិនអាចនៅអនាគត")
    since = period - timedelta(days=get_settings().PRICE_SAMPLE_WINDOW_DAYS - 1)
    rows = (await a.db.execute(select(PriceSample).where(
        PriceSample.crop_id == body.crop_id, PriceSample.area == body.area, PriceSample.grade == body.grade, PriceSample.currency == body.currency,
        PriceSample.review_state == "APPROVED", PriceSample.observed_on.between(since, period)))).scalars().all()
    values = [v for v in (per_kg(s) for s in rows) if v is not None]
    cell = (PriceBulletin.crop_id == body.crop_id, PriceBulletin.area == body.area, PriceBulletin.grade == body.grade, PriceBulletin.currency == body.currency, PriceBulletin.unit == "kg", PriceBulletin.period_on == period)
    b = (await a.db.execute(select(PriceBulletin).where(*cell).with_for_update())).scalar_one_or_none()
    if b is not None and b.published_at:
        raise conflict("DUPLICATE_BULLETIN", "This period is already published", "ព្រឹត្តិបត្រសម្រាប់រយៈពេលនេះបានផ្សព្វផ្សាយរួចហើយ")
    if b is None:
        b = PriceBulletin(crop_id=body.crop_id, area=body.area, grade=body.grade, currency=body.currency, unit="kg", period_on=period, created_by=a.cu.id)
        a.db.add(b)
    b.sample_count = len(values)
    b.median = median_of(values) if len(values) >= get_settings().PRICE_MIN_SAMPLES else None
    return await bulletins.done(a, b, "GENERATE", sample_count=b.sample_count, median=b.median, extra={"excluded": len(rows) - len(values)})


@router.post("/price-bulletins/{id}/publish", tags=["price-bulletins"])
async def publish_bulletin(id: uuid.UUID, body: Empty, a: Act = allow("demand", "manage")):
    """API-SRC-022 / FR-051: an insufficient cell may be published, but it shows no benchmark."""
    _publisher(a)
    b = await bulletins.lock(a, id)
    if b.published_at:
        raise conflict("INVALID_STATE", "The bulletin is already published", "ព្រឹត្តិបត្រនេះបានផ្សព្វផ្សាយរួចហើយ")
    b.published_at = clock.now()
    return await bulletins.done(a, b, "PUBLISH")


__all__ = ["router", "listings", "requests", "CurrentUser", "get_current_user", "my_farm_ids", "available_for", "Mandate", "mandate_invalid", "pools"]
