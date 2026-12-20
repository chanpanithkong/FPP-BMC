"""M02 Farms and cooperative mandates; M03 Crop seasons and field updates."""
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional, Sequence
import uuid

from fastapi import APIRouter
from pydantic import Field
from sqlalchemy import func, or_, select

from app.core import clock
from app.core.act import Act, allow, invalid, mandate_invalid
from app.core.exceptions import conflict, forbidden
from app.models.access import SELLER_KINDS, Organization
from app.models.auth import User
from app.models.farming import (
    MILESTONE_KINDS, SEASON_TRANSITIONS, STAGES, Crop, Farm, Location, LocationShare, Mandate, Milestone, Observation, Plot, Season,
)
from app.models.harvest import Forecast, SupplyPool
from app.models.market import Listing
from app.models.trade import Reservation
from app.services import alerts, capacity
from app.services.capacity import active_mandate_filter, mandate_active, my_farm_ids, my_season_ids
from app.services.common import assert_transition
from app.services.resource import Body, Coord, Edit, Qty, Reason, Resource, Text1, add_labels, next_doc_no, patch, serialize, utc

router = APIRouter()


class Empty(Body):
    note: Optional[str] = Field(default=None, max_length=500)


# ================================================================ authority
async def farm_authority(a: Act, farm: Farm, crop_id: Optional[uuid.UUID] = None) -> Optional[Mandate]:
    """Owner -> None. Mandated cooperative -> the mandate. Anyone else -> 403 (SRS 16.3)."""
    mine = a.require_org()
    if farm.organization_id == mine:
        return None
    rows = (await a.db.execute(select(Mandate).where(Mandate.farm_id == farm.id, Mandate.agent_id == mine, *active_mandate_filter()))).scalars().all()
    for m in rows:
        if crop_id is None or str(crop_id) in m.crop_scope:
            return m
    raise mandate_invalid("Only the farm owner or a mandated cooperative may do this", "មានតែម្ចាស់កសិដ្ឋាន ឬសហគមន៍ដែលមានអាណត្តិប៉ុណ្ណោះ")


async def season_authority(a: Act, season: Season) -> Optional[Mandate]:
    return await farm_authority(a, await a.find(Farm, season.farm_id), season.crop_id)


# ================================================================ farms
PUBLIC_FARM = ("id", "display_name", "province", "commune", "public_area", "verified", "published_at")


async def _my_farms(a: Act) -> set[uuid.UUID]:
    return set((await a.db.execute(my_farm_ids(a.org_id))).scalars().all())


async def farm_view(a: Act, rows: Sequence[Farm]) -> list[dict[str, Any]]:
    """FR-010: other parties get the approved public area only; coordinates live in `locations`."""
    mine = await _my_farms(a)
    out = [serialize(f) if a.is_staff or f.id in mine else {k: v for k, v in serialize(f).items() if k in PUBLIC_FARM} for f in rows]
    return await add_labels(a.db, out)


farms = Resource(router, "/farms", Farm, "farms", ("API-FAR-001", "API-FAR-002", "API-FAR-005"),
                 lambda a: None if a.is_staff else or_(Farm.id.in_(my_farm_ids(a.org_id)), Farm.published_at.is_not(None)), farm_view,
                 search=(Farm.display_name, Farm.province, Farm.commune), filters=("province", "verified"), sort=("display_name",))


class FarmNew(Body):
    display_name: Text1
    province: str = Field(min_length=2, max_length=80)
    district: str = Field(min_length=2, max_length=80)
    commune: str = Field(min_length=2, max_length=80)


@router.post("/farms/register", tags=["farms"])
async def register_farm(body: FarmNew, a: Act = allow("farms", "manage")):
    """API-FAR-004 / FR-009: each farm belongs to a verified seller. The badge comes from the verification, never from input."""
    org_id = a.trader()
    org = a.cu.org
    if org.kind not in SELLER_KINDS:
        raise mandate_invalid("Only farmer and cooperative organizations register farms")
    if org.verified_at is None:
        raise conflict("VERIFICATION_REQUIRED", "Your organization must be verified before it registers farms", "អង្គភាពត្រូវផ្ទៀងផ្ទាត់ជាមុនសិន")
    if (await a.db.execute(select(Farm.id).where(Farm.organization_id == org_id, Farm.display_name == body.display_name))).first():
        raise conflict("DUPLICATE_FARM", "You already registered a farm with this name", "កសិដ្ឋានឈ្មោះនេះមានរួចហើយ")
    f = Farm(**body.model_dump(), organization_id=org_id, public_area=f"{body.commune}, {body.province}", verified=True, created_by=a.cu.id)
    a.db.add(f)
    return await farms.done(a, f, "REGISTER")


class PublishFarm(Body):
    public_area: Optional[str] = Field(default=None, min_length=3, max_length=200)


@router.post("/farms/{id}/publish", tags=["farms"])
async def publish_farm(id: uuid.UUID, body: PublishFarm, a: Act = allow("farms", "manage")):
    """API-FAR-003 / FR-010"""
    a.trader()
    f = await farms.lock(a, id)
    a.party(f.organization_id, message="Only the farm owner may publish the farm")
    if f.published_at is not None:
        raise conflict("INVALID_STATE", "The farm is already published", "កសិដ្ឋាននេះបានផ្សព្វផ្សាយរួចហើយ")
    if a.cu.org.verified_at is None:
        raise conflict("VERIFICATION_REQUIRED", "The seller verification is missing or expired", "ការផ្ទៀងផ្ទាត់អ្នកលក់បានផុតកំណត់")
    f.public_area, f.published_at = body.public_area or f.public_area, clock.now()
    return await farms.done(a, f, "PUBLISH")


# ================================================================ plots
plots = Resource(router, "/plots", Plot, "farms", ("API-FAR-006", "API-FAR-007", "API-FAR-010"),
                 lambda a: None if a.is_staff else Plot.farm_id.in_(my_farm_ids(a.org_id)), search=(Plot.plot_code, Plot.land_ref),
                 filters=("farm_id", "active"), sort=("plot_code", "area_ha"))


class PlotNew(Body):
    farm_id: uuid.UUID
    plot_code: str = Field(min_length=1, max_length=30)
    area_ha: Qty
    land_ref: Optional[str] = Field(default=None, max_length=120)


@router.post("/plots/register", tags=["plots"])
async def register_plot(body: PlotNew, a: Act = allow("farms", "manage")):
    """API-FAR-009 / FR-011"""
    farm = await farms.lock(a, body.farm_id)
    a.party(farm.organization_id, message="Only the farm owner may register plots")
    code = body.plot_code.upper()
    if (await a.db.execute(select(Plot.id).where(Plot.farm_id == farm.id, Plot.plot_code == code))).first():
        raise conflict("DUPLICATE_PLOT", f"Plot {code} is already registered on this farm", f"ក្បាលដី {code} មានរួចហើយក្នុងកសិដ្ឋាននេះ")
    p = Plot(farm_id=farm.id, plot_code=code, area_ha=body.area_ha, land_ref=body.land_ref, created_by=a.cu.id)
    a.db.add(p)
    return await plots.done(a, p, "REGISTER")


@router.post("/plots/{id}/retire", tags=["plots"])
async def retire_plot(id: uuid.UUID, body: Empty, a: Act = allow("farms", "manage")):
    """API-FAR-008 / FR-012: the row and its season links stay."""
    p = await plots.lock(a, id)
    a.party((await a.find(Farm, p.farm_id)).organization_id, message="Only the farm owner may retire plots")
    if not p.active:
        raise conflict("INVALID_STATE", "The plot is already retired", "ក្បាលដីនេះបានឈប់ប្រើរួចហើយ")
    if (await a.db.execute(select(Season.id).where(Season.plot_id == p.id, Season.status != "CLOSED"))).first():
        raise conflict("OPEN_SEASON", "Close the open season on this plot first", "សូមបិទរដូវដាំដុះលើក្បាលដីនេះជាមុន")
    p.active = False
    return await plots.done(a, p, "RETIRE", reason=body.note)


# ================================================================ locations
def _trade_parties(farm_id_col: Any):
    """Buyers with a confirmed claim or a live order on the farm's supply (FR-014)."""
    from app.models.trade import Order

    return (
        select(Reservation.buyer_id).join(SupplyPool, SupplyPool.id == Reservation.pool_id).join(Season, Season.id == SupplyPool.season_id)
        .outerjoin(Order, Order.reservation_id == Reservation.id)
        .where(Season.farm_id == farm_id_col, or_(Reservation.status == "CONFIRMED", (Reservation.status == "CONVERTED") & Order.status.in_(("PLACED", "CONFIRMED", "ALLOCATED", "DELIVERED"))))
    )


def location_scope(a: Act):
    if a.cu.role_code == "SUPER_ADMIN":
        return None
    shared = select(LocationShare.location_id).where(LocationShare.organization_id == a.org_id)
    return or_(
        Location.farm_id.in_(my_farm_ids(a.org_id)),
        Location.id.in_(shared) & (a.org_id is not None) & _trade_parties(Location.farm_id).where(Reservation.buyer_id == a.org_id).correlate(Location).exists(),
    )


async def location_view(a: Act, rows: Sequence[Location]) -> list[dict[str, Any]]:
    mine = await _my_farms(a)
    out = []
    for loc in rows:
        d = serialize(loc, () if loc.farm_id in mine else ("consent_ref",))
        if loc.farm_id in mine:
            d["shared_with"] = (await add_labels(a.db, [{"organization_id": str(x)} for x in (await a.db.execute(
                select(LocationShare.organization_id).where(LocationShare.location_id == loc.id))).scalars().all()]))
        out.append(d)
    return await add_labels(a.db, out)


locations = Resource(router, "/locations", Location, "farms", ("API-FAR-011", "API-FAR-013", "API-FAR-017"), location_scope, location_view,
                     search=(Location.instructions,), filters=("farm_id",))


class LocationNew(Body):
    farm_id: uuid.UUID
    latitude: Coord
    longitude: Coord
    instructions: Optional[str] = Field(default=None, max_length=1000)
    permitted_from: Optional[datetime] = None
    consent_ref: Optional[str] = Field(default=None, max_length=255)


class LocationEdit(Edit):
    latitude: Optional[Coord] = None
    longitude: Optional[Coord] = None
    instructions: Optional[str] = Field(default=None, max_length=1000)
    permitted_from: Optional[datetime] = None
    consent_ref: Optional[str] = Field(default=None, max_length=255)


def _check_point(lat: Optional[Decimal], lng: Optional[Decimal]) -> None:
    if lat is None or not Decimal(-90) <= lat <= Decimal(90):
        raise invalid("INVALID_LATITUDE", "Latitude must be between -90 and 90", "រយៈទទឹងត្រូវនៅចន្លោះ -90 និង 90")
    if lng is None or not Decimal(-180) <= lng <= Decimal(180):
        raise invalid("INVALID_LONGITUDE", "Longitude must be between -180 and 180", "រយៈបណ្តោយត្រូវនៅចន្លោះ -180 និង 180")


@router.post("/locations", status_code=201, tags=["locations"])
async def create_location(body: LocationNew, a: Act = allow("farms", "create")):
    """API-FAR-012 / FR-013"""
    farm = await farms.visible(a, body.farm_id)
    await farm_authority(a, farm)
    _check_point(body.latitude, body.longitude)
    data = body.model_dump()
    data["permitted_from"] = utc(body.permitted_from) if body.permitted_from else None
    loc = Location(**data, created_by=a.cu.id)
    a.db.add(loc)
    return await locations.done(a, loc, "CREATE")


@router.patch("/locations/{id}", tags=["locations"])
async def edit_location(id: uuid.UUID, body: LocationEdit, a: Act = allow("farms", "update")):
    """API-FAR-014. A moved pin must be verified again."""
    loc = await locations.lock(a, id)
    await farm_authority(a, await a.find(Farm, loc.farm_id))
    changes = patch(loc, body)
    _check_point(loc.latitude, loc.longitude)
    if {"latitude", "longitude"} & changes.keys():
        loc.verified_at = None
    return await locations.done(a, loc, "UPDATE")


@router.post("/locations/{id}/verify", tags=["locations"])
async def verify_location(id: uuid.UUID, body: Empty, a: Act = allow("farms", "manage")):
    """API-FAR-015 / FR-013: the pin is inside Cambodia, has a landmark and the farmer's consent."""
    loc = await locations.lock(a, id)
    await farm_authority(a, await a.find(Farm, loc.farm_id))
    if not (Decimal("9.5") <= loc.latitude <= Decimal("15") and Decimal("102") <= loc.longitude <= Decimal("108")):
        raise invalid("OUTSIDE_SERVICE_AREA", "The pin is outside Cambodia", "ទីតាំងនៅក្រៅប្រទេសកម្ពុជា")
    if not loc.instructions or not loc.consent_ref:
        raise invalid("LANDMARK_REQUIRED", "Add a landmark and the farmer's consent reference first", "សូមបន្ថែមសញ្ញាសម្គាល់ និងឯកសារយល់ព្រមជាមុន")
    loc.verified_at = clock.now()
    return await locations.done(a, loc, "VERIFY")


class Share(Body):
    organization_id: uuid.UUID


@router.post("/locations/{id}/share", tags=["locations"])
async def share_location(id: uuid.UUID, body: Share, a: Act = allow("farms", "manage")):
    """API-FAR-016 / FR-014: only with a party to a confirmed claim or order; access ends with the trade."""
    loc = await locations.lock(a, id)
    await farm_authority(a, await a.find(Farm, loc.farm_id))
    if loc.verified_at is None:
        raise conflict("INVALID_STATE", "Verify the location before sharing it", "សូមផ្ទៀងផ្ទាត់ទីតាំងមុនពេលចែករំលែក")
    if not (await a.db.execute(_trade_parties(loc.farm_id).where(Reservation.buyer_id == body.organization_id))).first():
        raise conflict("NO_TRADE_RELATION", "This organization has no confirmed trade with the farm", "អង្គភាពនេះមិនមានជំនួញបញ្ជាក់ជាមួយកសិដ្ឋានទេ")
    if not (await a.db.execute(select(LocationShare.id).where(LocationShare.location_id == loc.id, LocationShare.organization_id == body.organization_id))).first():
        a.db.add(LocationShare(location_id=loc.id, organization_id=body.organization_id, created_by=a.cu.id))
        await alerts.queue(a.db, await alerts.members(a.db, body.organization_id), kind="LOCATION_SHARED", title="Collection directions were shared with you", href=f"/far/locations?open={loc.id}", entity=loc)
    return await locations.done(a, loc, "SHARE", organization_id=str(body.organization_id))


# ================================================================ mandates
async def mandate_view(a: Act, rows: Sequence[Mandate]) -> list[dict[str, Any]]:
    names = {str(c.id): f"{c.name_en} {c.variety}" for c in (await a.db.execute(select(Crop))).scalars().all()}
    d = clock.today()
    out = []
    for m in rows:
        x = serialize(m)
        x["crop_scope_label"] = ", ".join(names.get(c, c) for c in m.crop_scope)
        x["state"] = "REVOKED" if m.revoked_at else "PROPOSED" if not m.approved_at else "EXPIRED" if d > m.ends_on else "SCHEDULED" if d < m.starts_on else "ACTIVE"
        x["can_approve"] = m.approved_at is None and m.revoked_at is None and a.org_id is not None and a.org_id != m.proposed_by_org
        out.append(x)
    return await add_labels(a.db, out)


mandates = Resource(router, "/mandates", Mandate, "farms", ("API-FAR-018", "API-FAR-020", "API-FAR-024"),
                    lambda a: None if a.is_staff else or_(Mandate.agent_id == a.org_id, Mandate.farm_id.in_(select(Farm.id).where(Farm.organization_id == a.org_id))),
                    mandate_view, filters=("farm_id", "agent_id"), sort=("starts_on", "ends_on"))


class Limits(Body):
    max_quantity: Optional[Qty] = None


class MandateNew(Body):
    farm_id: uuid.UUID
    agent_id: uuid.UUID
    crop_scope: list[uuid.UUID] = Field(min_length=1, max_length=50)
    starts_on: date
    ends_on: date
    limits: Limits = Limits()


class MandateEdit(Edit):
    crop_scope: Optional[list[uuid.UUID]] = Field(default=None, min_length=1, max_length=50)
    starts_on: Optional[date] = None
    ends_on: Optional[date] = None
    limits: Optional[Limits] = None


async def _check_scope(a: Act, crop_ids: list[uuid.UUID]) -> list[str]:
    found = (await a.db.execute(select(func.count(Crop.id)).where(Crop.id.in_(crop_ids), Crop.published_at.is_not(None)))).scalar()
    if found != len(set(crop_ids)):
        raise invalid("INVALID_CROP", "Choose published crops only", "សូមជ្រើសរើសដំណាំដែលបានផ្សព្វផ្សាយ")
    return sorted({str(c) for c in crop_ids})


def _limits(v: Optional[Limits]) -> dict[str, Any]:
    return {"max_quantity": str(v.max_quantity)} if v and v.max_quantity is not None else {}


@router.post("/mandates", status_code=201, tags=["mandates"])
async def create_mandate(body: MandateNew, a: Act = allow("farms", "create")):
    """API-FAR-019 / FR-015: either party proposes; the other one approves."""
    farm = await farms.visible(a, body.farm_id)
    agent = await a.find(Organization, body.agent_id)
    mine = a.party(farm.organization_id, agent.id, message="Only the farm owner or the cooperative may propose a mandate")
    if agent.kind != "COOPERATIVE" or not agent.active or agent.id == farm.organization_id:
        raise invalid("INVALID_AGENT", "Choose an active cooperative", "សូមជ្រើសរើសសហគមន៍ដែលសកម្ម")
    if body.ends_on < body.starts_on or body.ends_on < clock.today():
        raise invalid("INVALID_WINDOW", "The mandate end date is not valid", "កាលបរិច្ឆេទបញ្ចប់មិនត្រឹមត្រូវ")
    m = Mandate(farm_id=farm.id, agent_id=agent.id, crop_scope=await _check_scope(a, body.crop_scope), starts_on=body.starts_on, ends_on=body.ends_on,
                limits=_limits(body.limits), proposed_by_org=mine, created_by=a.cu.id)
    a.db.add(m)
    await a.db.flush()
    other = agent.id if mine == farm.organization_id else farm.organization_id
    await alerts.queue(a.db, await alerts.members(a.db, other), kind="MANDATE", title=f"Mandate proposal for {farm.display_name}", href=f"/far/mandates?open={m.id}", entity=m)
    return await mandates.done(a, m, "CREATE")


@router.patch("/mandates/{id}", tags=["mandates"])
async def edit_mandate(id: uuid.UUID, body: MandateEdit, a: Act = allow("farms", "update")):
    """API-FAR-021. Signed mandates are immutable; revoke and propose again."""
    m = await mandates.lock(a, id)
    a.party(m.proposed_by_org, message="Only the proposing party may edit the proposal")
    if m.approved_at or m.revoked_at:
        raise conflict("INVALID_STATE", "Only an open proposal can be edited", "អាចកែបានតែសំណើដែលមិនទាន់អនុម័ត")
    scope = await _check_scope(a, body.crop_scope) if body.crop_scope else m.crop_scope
    limits = _limits(body.limits) if body.limits is not None else m.limits
    patch(m, body)
    m.crop_scope, m.limits = scope, limits
    if m.starts_on is None or m.ends_on is None or m.ends_on < m.starts_on:
        raise invalid("INVALID_WINDOW", "The mandate end date is not valid")
    return await mandates.done(a, m, "UPDATE")


@router.post("/mandates/{id}/approve", tags=["mandates"])
async def approve_mandate(id: uuid.UUID, body: Empty, a: Act = allow("farms", "manage")):
    """API-FAR-022: signed by the party that did not propose it."""
    a.trader()
    m = await mandates.lock(a, id)
    farm = await a.find(Farm, m.farm_id)
    mine = a.party(farm.organization_id, m.agent_id)
    if mine == m.proposed_by_org or a.cu.id == m.created_by:
        raise forbidden("The other party must approve this mandate")
    if m.approved_at or m.revoked_at or m.ends_on < clock.today():
        raise conflict("INVALID_STATE", "This proposal can no longer be approved", "សំណើនេះមិនអាចអនុម័តបានទៀតទេ")
    m.approved_at, m.approved_by = clock.now(), a.cu.id
    return await mandates.done(a, m, "APPROVE")


class Revoke(Body):
    reason: Reason


@router.post("/mandates/{id}/revoke", tags=["mandates"])
async def revoke_mandate(id: uuid.UUID, body: Revoke, a: Act = allow("farms", "manage")):
    """API-FAR-023 / FR-016: new commitments stop at once. Existing orders stay with their parties."""
    m = await mandates.lock(a, id)
    farm = await a.find(Farm, m.farm_id)
    a.party(farm.organization_id, m.agent_id)
    if m.revoked_at:
        raise conflict("INVALID_STATE", "The mandate is already revoked", "អាណត្តិនេះបានដកហូតរួចហើយ")
    m.revoked_at, m.revoke_reason = clock.now(), body.reason
    for listing in (await a.db.execute(select(Listing).where(Listing.mandate_id == m.id, Listing.status == "PUBLISHED").with_for_update())).scalars().all():
        listing.status = "PAUSED"
        await a.audit("PAUSE", listing, reason="Mandate revoked")
    await alerts.queue(a.db, await alerts.members(a.db, farm.organization_id, m.agent_id), kind="MANDATE", title=f"Mandate for {farm.display_name} was revoked", message=body.reason, entity=m)
    return await mandates.done(a, m, "REVOKE", reason=body.reason)


# ================================================================ crops
async def crop_view(a: Act, rows: Sequence[Crop]) -> list[dict[str, Any]]:
    return [{**serialize(c), "state": "RETIRED" if c.retired_at else "PUBLISHED" if c.published_at else "DRAFT"} for c in rows]


crops = Resource(router, "/crops", Crop, "seasons", ("API-CRP-001", "API-CRP-003", "API-CRP-007"),
                 lambda a: None if a.is_staff else or_(Crop.published_at.is_not(None), Crop.created_by == a.cu.id), crop_view,
                 search=(Crop.name_en, Crop.name_km, Crop.variety), filters=("name_en",), sort=("variety",), default_sort="name_en")


class CropNew(Body):
    name_km: str = Field(min_length=1, max_length=120)
    name_en: str = Field(min_length=1, max_length=120)
    variety: str = Field(min_length=1, max_length=120)
    base_unit: str = Field(default="kg", pattern="^kg$")
    grade_scheme: dict[str, str] = Field(min_length=1, max_length=20)


class CropEdit(Edit):
    name_km: Optional[str] = Field(default=None, min_length=1, max_length=120)
    name_en: Optional[str] = Field(default=None, min_length=1, max_length=120)
    variety: Optional[str] = Field(default=None, min_length=1, max_length=120)
    grade_scheme: Optional[dict[str, str]] = Field(default=None, min_length=1, max_length=20)


def _crop_owner(a: Act, c: Crop) -> None:
    if a.cu.role_code != "SUPER_ADMIN" and c.created_by != a.cu.id:
        raise forbidden("Only the person who added this crop may change it")


@router.post("/crops", status_code=201, tags=["crops"])
async def create_crop(body: CropNew, a: Act = allow("seasons", "create")):
    """API-CRP-002 / FR-017"""
    if (await a.db.execute(select(Crop.id).where(func.lower(Crop.name_en) == body.name_en.lower(), func.lower(Crop.variety) == body.variety.lower()))).first():
        raise conflict("DUPLICATE_CROP", "This crop and variety already exist", "ដំណាំ និងពូជនេះមានរួចហើយ")
    c = Crop(**body.model_dump(), created_by=a.cu.id)
    a.db.add(c)
    return await crops.done(a, c, "CREATE")


@router.patch("/crops/{id}", tags=["crops"])
async def edit_crop(id: uuid.UUID, body: CropEdit, a: Act = allow("seasons", "update")):
    """API-CRP-004. Published definitions are fixed because trades refer to them (FR-018)."""
    c = await crops.lock(a, id)
    _crop_owner(a, c)
    if c.published_at:
        raise conflict("INVALID_STATE", "A published crop cannot be edited. Retire it and add a new variety.", "ដំណាំដែលបានផ្សព្វផ្សាយមិនអាចកែបានទេ")
    if any(v is None for v in body.model_dump(exclude_unset=True).values()):
        raise invalid("VALUE_REQUIRED", "Fields cannot be empty")
    patch(c, body)
    return await crops.done(a, c, "UPDATE")


@router.post("/crops/{id}/publish", tags=["crops"])
async def publish_crop(id: uuid.UUID, body: Empty, a: Act = allow("seasons", "manage")):
    """API-CRP-005"""
    c = await crops.lock(a, id)
    _crop_owner(a, c)
    if c.published_at:
        raise conflict("INVALID_STATE", "The crop is already published", "ដំណាំនេះបានផ្សព្វផ្សាយរួចហើយ")
    c.published_at = clock.now()
    return await crops.done(a, c, "PUBLISH")


@router.post("/crops/{id}/retire", tags=["crops"])
async def retire_crop(id: uuid.UUID, body: Empty, a: Act = allow("seasons", "manage")):
    """API-CRP-006 / FR-018: the definition stays for earlier sales."""
    c = await crops.lock(a, id)
    _crop_owner(a, c)
    if not c.published_at or c.retired_at:
        raise conflict("INVALID_STATE", "Only a published crop can be retired", "អាចឈប់ប្រើបានតែដំណាំដែលបានផ្សព្វផ្សាយ")
    c.retired_at = clock.now()
    return await crops.done(a, c, "RETIRE", reason=body.note)


# ================================================================ seasons
def traded_season_ids():
    """Seasons that have a published listing are public field stories for buyers."""
    return select(SupplyPool.season_id).join(Listing, Listing.pool_id == SupplyPool.id).where(Listing.status == "PUBLISHED")


async def season_view(a: Act, rows: Sequence[Season]) -> list[dict[str, Any]]:
    mine = await _my_farms(a)
    out = [serialize(s, () if a.is_staff or s.farm_id in mine else ("owner_id", "plot_id", "area_ha", "created_by", "updated_by")) for s in rows]
    return await add_labels(a.db, out)


seasons = Resource(router, "/seasons", Season, "seasons", ("API-CRP-008", "API-CRP-009", "API-CRP-012"),
                   lambda a: None if a.is_staff else or_(Season.farm_id.in_(my_farm_ids(a.org_id)), Season.id.in_(traded_season_ids())), season_view,
                   search=(Season.doc_no,), filters=("status", "farm_id", "crop_id", "plot_id"), sort=("planted_on", "doc_no"))


class SeasonNew(Body):
    plot_id: uuid.UUID
    crop_id: uuid.UUID
    planted_on: date
    area_ha: Qty


@router.post("/seasons/open", tags=["seasons"])
async def open_season(body: SeasonNew, a: Act = allow("seasons", "manage")):
    """API-CRP-011 / FR-019"""
    a.trader()
    plot = await plots.lock(a, body.plot_id)
    farm = await a.find(Farm, plot.farm_id)
    crop = await crops.visible(a, body.crop_id)
    await farm_authority(a, farm, crop.id)
    if not plot.active:
        raise conflict("PLOT_RETIRED", "A retired plot cannot start a new season", "ក្បាលដីដែលឈប់ប្រើមិនអាចចាប់ផ្តើមរដូវថ្មីបានទេ")
    if not crop.published_at or crop.retired_at:
        raise conflict("CROP_RETIRED", "Choose a published crop", "សូមជ្រើសរើសដំណាំដែលបានផ្សព្វផ្សាយ")
    used = (await a.db.execute(select(func.coalesce(func.sum(Season.area_ha), 0)).where(Season.plot_id == plot.id, Season.status != "CLOSED"))).scalar()
    if Decimal(str(used)) + body.area_ha > plot.area_ha:
        raise invalid("AREA_EXCEEDS_PLOT", f"Only {plot.area_ha - Decimal(str(used)):f} ha is free on this plot", "ផ្ទៃដីលើសទំហំក្បាលដី")
    s = Season(doc_no=await next_doc_no(a.db, "SEA"), status="OPEN", farm_id=farm.id, owner_id=a.cu.id, created_by=a.cu.id, **body.model_dump())
    a.db.add(s)
    return await seasons.done(a, s, "OPEN")


@router.post("/seasons/{id}/close", tags=["seasons"])
async def close_season(id: uuid.UUID, body: Empty, a: Act = allow("seasons", "manage")):
    """API-CRP-010 / FR-020: needs a final measured harvest and no open promise."""
    s = await seasons.lock(a, id)
    await season_authority(a, s)
    assert_transition(SEASON_TRANSITIONS, s.status, "CLOSED", "Season")
    pid = (await a.db.execute(select(SupplyPool.id).where(SupplyPool.season_id == s.id))).scalar_one_or_none()
    if pid is not None:
        pool = await capacity.lock_pool(a.db, pid)
        if pool.held > 0 or pool.committed > 0:
            raise conflict("OPEN_COMMITMENTS", "Open holds or orders prevent closure", "ការកក់ទុក ឬការបញ្ជាទិញដែលនៅបើករារាំងការបិទ",
                           {"held": f"{pool.held.normalize():f}", "committed": f"{pool.committed.normalize():f}"})
        if pool.phase != "FINAL":
            raise conflict("HARVEST_NOT_FINAL", "Record the final measured yield first", "សូមកត់ត្រាទិន្នផលចុងក្រោយជាមុន")
        for listing in (await a.db.execute(select(Listing).where(Listing.pool_id == pool.id, Listing.status == "PUBLISHED"))).scalars().all():
            listing.status = "CLOSED"
            await a.audit("CLOSE", listing, reason="Season closed")
    s.status = "CLOSED"
    await alerts.cancel(a.db, alerts.AlertTask.entity_type == "Season", alerts.AlertTask.entity_id == str(s.id))
    return await seasons.done(a, s, "CLOSE", reason=body.note)


# ================================================================ observations
async def observation_view(a: Act, rows: Sequence[Observation]) -> list[dict[str, Any]]:
    mine = set((await a.db.execute(my_season_ids(a.org_id))).scalars().all())
    ids = [o.id for o in rows]
    corrected = set((await a.db.execute(select(Observation.prior_id).where(Observation.prior_id.in_(ids)))).scalars().all()) if ids else set()
    out = []
    for o in rows:
        d = serialize(o, () if a.is_staff or o.season_id in mine else ("actor_id", "photo_ref", "created_by", "updated_by"))
        d["submitted_at"] = d["created_at"]
        d["corrected"] = o.id in corrected
        out.append(d)
    return await add_labels(a.db, out)


observations = Resource(router, "/observations", Observation, "seasons", ("API-CRP-013", "API-CRP-014", ""),
                        lambda a: None if a.is_staff else or_(Observation.season_id.in_(my_season_ids(a.org_id)), Observation.season_id.in_(traded_season_ids())),
                        observation_view, search=(Observation.note, Observation.stage), filters=("season_id", "stage"), sort=("observed_on",))
STAGE = f"^({'|'.join(STAGES)})$"


class ObservationNew(Body):
    season_id: uuid.UUID
    stage: str = Field(pattern=STAGE)
    observed_on: date
    note: Optional[str] = Field(default=None, max_length=2000)
    photo_ref: Optional[str] = Field(default=None, max_length=255)


class Correction(Body):
    stage: str = Field(pattern=STAGE)
    observed_on: date
    note: str = Field(min_length=3, max_length=2000)
    photo_ref: Optional[str] = Field(default=None, max_length=255)


async def _observe(a: Act, season: Season, body: Any, prior: Optional[Observation]) -> Observation:
    await season_authority(a, season)
    if season.status == "CLOSED":
        raise conflict("INVALID_STATE", "The season is closed", "រដូវនេះបានបិទហើយ")
    if not season.planted_on <= body.observed_on <= clock.today():
        raise invalid("INVALID_DATE", "The observation date must be between planting and today", "កាលបរិច្ឆេទសង្កេតត្រូវនៅចន្លោះថ្ងៃដាំ និងថ្ងៃនេះ")
    o = Observation(season_id=season.id, stage=body.stage, observed_on=body.observed_on, note=body.note, photo_ref=body.photo_ref,
                    actor_id=a.cu.id, created_by=a.cu.id, prior_id=prior.id if prior else None)
    a.db.add(o)
    return o


@router.post("/observations/record", tags=["observations"])
async def record_observation(body: ObservationNew, a: Act = allow("seasons", "manage")):
    """API-CRP-016 / FR-021: the observed date and the submission time are separate."""
    return await observations.done(a, await _observe(a, await seasons.visible(a, body.season_id), body, None), "RECORD")


@router.post("/observations/{id}/correct", tags=["observations"])
async def correct_observation(id: uuid.UUID, body: Correction, a: Act = allow("seasons", "manage")):
    """API-CRP-015 / FR-022: appends a new entry that refers to the original."""
    prior = await observations.lock(a, id)
    if (await a.db.execute(select(Observation.id).where(Observation.prior_id == prior.id))).first():
        raise conflict("INVALID_STATE", "Correct the latest entry instead", "សូមកែកំណត់ត្រាចុងក្រោយជំនួសវិញ")
    return await observations.done(a, await _observe(a, await seasons.visible(a, prior.season_id), body, prior), "CORRECT", prior_id=str(prior.id))


# ================================================================ milestones
async def milestone_view(a: Act, rows: Sequence[Milestone]) -> list[dict[str, Any]]:
    d = clock.today()
    return await add_labels(a.db, [{**serialize(m), "state": "DONE" if m.completed_at else "OVERDUE" if m.target_on < d else "DUE"} for m in rows])


milestones = Resource(router, "/milestones", Milestone, "seasons", ("API-CRP-017", "API-CRP-019", "API-CRP-023"),
                      lambda a: None if a.is_staff else Milestone.season_id.in_(my_season_ids(a.org_id)), milestone_view,
                      search=(Milestone.kind,), filters=("season_id", "owner_id", "kind"), sort=("target_on",), default_sort="target_on")


class MilestoneNew(Body):
    season_id: uuid.UUID
    kind: str = Field(pattern=f"^({'|'.join(MILESTONE_KINDS)})$")
    target_on: date
    owner_id: Optional[uuid.UUID] = None


class MilestoneEdit(Edit):
    kind: Optional[str] = Field(default=None, pattern=f"^({'|'.join(MILESTONE_KINDS)})$")


class Schedule(Body):
    target_on: date
    owner_id: Optional[uuid.UUID] = None


async def _remind(a: Act, m: Milestone, season: Season) -> None:
    """One pending reminder per milestone, at 07:00 local time on the target date."""
    await a.db.flush()
    await alerts.cancel(a.db, alerts.AlertTask.entity_type == "Milestone", alerts.AlertTask.entity_id == str(m.id))
    due = utc(datetime(m.target_on.year, m.target_on.month, m.target_on.day, 7, tzinfo=clock.LOCAL_TZ))
    await alerts.queue(a.db, [m.owner_id], kind="MILESTONE", title=f"{season.doc_no}: {m.kind.replace('_', ' ').lower()} is due", href=f"/crp/milestones?open={m.id}", entity=m, due_at=due)


async def _owner(a: Act, season: Season, owner_id: Optional[uuid.UUID]) -> uuid.UUID:
    farm = await a.find(Farm, season.farm_id)
    owner = owner_id or season.owner_id
    if owner not in await alerts.members(a.db, farm.organization_id, a.org_id) and owner != season.owner_id:
        raise invalid("INVALID_OWNER", "The owner must belong to the farm or its cooperative", "អ្នកទទួលខុសត្រូវត្រូវជាសមាជិកកសិដ្ឋាន ឬសហគមន៍")
    return (await a.find(User, owner)).id


@router.post("/milestones", status_code=201, tags=["milestones"])
async def create_milestone(body: MilestoneNew, a: Act = allow("seasons", "create")):
    """API-CRP-018 / FR-023"""
    season = await seasons.visible(a, body.season_id)
    await season_authority(a, season)
    if season.status == "CLOSED":
        raise conflict("INVALID_STATE", "The season is closed", "រដូវនេះបានបិទហើយ")
    m = Milestone(season_id=season.id, kind=body.kind, target_on=body.target_on, owner_id=await _owner(a, season, body.owner_id), created_by=a.cu.id)
    a.db.add(m)
    await _remind(a, m, season)
    return await milestones.done(a, m, "CREATE")


async def _open_milestone(a: Act, id: uuid.UUID) -> tuple[Milestone, Season]:
    m = await milestones.lock(a, id)
    season = await a.find(Season, m.season_id)
    await season_authority(a, season)
    if m.completed_at:
        raise conflict("INVALID_STATE", "This task is already complete", "កិច្ចការនេះបានបញ្ចប់រួចហើយ")
    return m, season


@router.patch("/milestones/{id}", tags=["milestones"])
async def edit_milestone(id: uuid.UUID, body: MilestoneEdit, a: Act = allow("seasons", "update")):
    """API-CRP-020"""
    m, season = await _open_milestone(a, id)
    if body.kind is None:
        raise invalid("VALUE_REQUIRED", "Choose a task type")
    patch(m, body)
    await _remind(a, m, season)
    return await milestones.done(a, m, "UPDATE")


@router.post("/milestones/{id}/schedule", tags=["milestones"])
async def schedule_milestone(id: uuid.UUID, body: Schedule, a: Act = allow("seasons", "manage")):
    """API-CRP-021 / FR-023"""
    m, season = await _open_milestone(a, id)
    m.target_on = body.target_on
    if body.owner_id:
        m.owner_id = await _owner(a, season, body.owner_id)
    await _remind(a, m, season)
    return await milestones.done(a, m, "SCHEDULE", target_on=str(m.target_on))


@router.post("/milestones/{id}/complete", tags=["milestones"])
async def complete_milestone(id: uuid.UUID, body: Empty, a: Act = allow("seasons", "manage")):
    """API-CRP-022 / FR-024: the pending reminder is cancelled."""
    m, _ = await _open_milestone(a, id)
    m.completed_at = clock.now()
    await alerts.cancel(a.db, alerts.AlertTask.entity_type == "Milestone", alerts.AlertTask.entity_id == str(m.id))
    return await milestones.done(a, m, "COMPLETE", reason=body.note)


__all__ = ["router", "farm_authority", "season_authority", "seasons", "crops", "mandate_active", "Forecast"]
