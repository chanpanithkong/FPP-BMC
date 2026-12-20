"""M01 Marketplace access: users, organizations, memberships, verifications, private evidence files."""
from datetime import date, datetime
import hashlib
import secrets
from typing import Any, Optional, Sequence
import uuid

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from pydantic import Field, model_validator
from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core import clock
from app.core.act import Act, allow, check_version, invalid, unavailable
from app.core.database import get_db
from app.core.deps import CurrentUser, active_memberships, get_current_user
from app.core.exceptions import conflict, forbidden
from app.core.rbac import MEMBERSHIP_ROLES, REVIEWER_ROLES
from app.core.security import hash_password
from app.models.access import SELLER_KINDS, VERIFICATION_TRANSITIONS, Membership, Organization, Verification
from app.models.auth import Attachment, AuditLog, RefreshToken, Role, User
from app.models.farming import Farm
from app.schemas.common import ok
from app.services import alerts, evidence, identity
from app.services.common import assert_transition
from app.services.resource import Body, Currency, Edit, Reason, Resource, Text1, add_labels, jsonable, next_doc_no, patch, serialize, utc
from app.services.storage_service import load_object, store_object

router = APIRouter()
KIND = "^(HOUSEHOLD_FARMER|COOPERATIVE|INDIVIDUAL|BUSINESS_BUYER)$"


# ================================================================ users
def user_out(u: User) -> dict[str, Any]:
    """Phone hash and code verifier are secrets and are never returned."""
    return {
        "id": str(u.id), "username": u.username, "full_name_en": u.full_name_en, "full_name_km": u.full_name_km, "phone": u.phone,
        "telegram_ref": u.telegram_ref, "role_code": u.role.code, "locale": u.preferred_lang, "active": u.is_active,
        "verified_at": jsonable(u.verified_at), "disabled_at": jsonable(u.disabled_at), "created_at": jsonable(u.created_at),
    }


async def _user(a: Act, id: uuid.UUID) -> User:
    if not a.is_staff and id != a.cu.id:
        raise unavailable()
    u = (await a.db.execute(select(User).options(selectinload(User.role)).where(User.id == id))).scalar_one_or_none()
    if u is None:
        raise unavailable()
    return u


class OrgNew(Body):
    kind: str = Field(pattern=KIND)
    name_en: Text1
    name_km: Text1
    region: str = Field(min_length=1, max_length=80)
    base_currency: Currency = "USD"


class RegisterUser(Body):
    phone: Optional[str] = None
    telegram_ref: Optional[str] = Field(default=None, min_length=3, max_length=80)
    full_name_en: str = Field(min_length=2, max_length=120)
    full_name_km: Optional[str] = Field(default=None, max_length=120)
    role_code: str = "BUYER"
    locale: str = Field(default="km", pattern="^(en|km)$")
    region: str = Field(default="Phnom Penh", max_length=80)
    organization: Optional[OrgNew] = None

    @model_validator(mode="after")
    def _check(self):
        if not self.phone and not self.telegram_ref:
            raise ValueError("Enter a phone number or a Telegram identity")
        if self.role_code not in MEMBERSHIP_ROLES:
            raise ValueError("This role cannot be registered here")
        return self


@router.post("/users/register", tags=["users"])
async def register_user(body: RegisterUser, a: Act = allow("users", "manage")):
    """API-IAM-004 / FR-001: one account per verified subject. A retry returns the existing account."""
    phone = identity.normalize_phone(body.phone) if body.phone else None
    phash = identity.phone_hash(phone) if phone else None

    async def existing() -> Optional[User]:
        conds = [c for c in (User.phone_hash == phash if phash else None, User.telegram_ref == body.telegram_ref if body.telegram_ref else None) if c is not None]
        found = (await a.db.execute(select(User).options(selectinload(User.role)).where(or_(*conds)))).scalars().all()
        if len(found) > 1:
            raise conflict("DUPLICATE_IDENTITY", "The phone and the Telegram identity belong to different accounts", "ទូរស័ព្ទ និង Telegram ជារបស់គណនីផ្សេងគ្នា")
        return found[0] if found else None

    if (u := await existing()) is not None:
        return ok({**user_out(u), "existing": True})
    role = (await a.db.execute(select(Role).where(Role.code == body.role_code))).scalar_one()
    username = f"u{(phash or hashlib.sha256((body.telegram_ref or '').encode()).hexdigest())[:12]}"
    u = User(
        username=username, email=f"{username}@phone.kampufarm.invalid", password_hash=hash_password(secrets.token_urlsafe(32)),
        full_name_en=body.full_name_en, full_name_km=body.full_name_km, phone=identity.mask_phone(phone) if phone else "-",
        phone_hash=phash, telegram_ref=body.telegram_ref, role_id=role.id, preferred_lang=body.locale, created_by=a.cu.id,
    )
    try:
        a.db.add(u)
        await a.db.flush()
    except IntegrityError:  # a concurrent retry created the same subject
        await a.db.rollback()
        u = await existing()
        if u is None:
            raise
        return ok({**user_out(u), "existing": True})
    org = None
    if body.organization is not None:
        org = Organization(**body.organization.model_dump(), active=body.organization.kind == "INDIVIDUAL", created_by=a.cu.id)
    elif body.role_code == "BUYER":  # personal buyers receive a private scope (SRS 10.1, FR-003)
        org = Organization(kind="INDIVIDUAL", name_en=body.full_name_en, name_km=body.full_name_km or body.full_name_en, region=body.region, active=True, created_by=a.cu.id)
    if org is not None:
        a.db.add(org)
        await a.db.flush()
        a.db.add(Membership(user_id=u.id, organization_id=org.id, role_code=body.role_code, starts_at=clock.now(), created_by=a.cu.id))
        await a.audit("CREATE", org, kind=org.kind)
    await a.audit("REGISTER", u, role_code=role.code)
    await a.db.commit()
    u = await _user(a, u.id)
    return ok({**user_out(u), "existing": False, "organization_id": str(org.id) if org else None})


class Disable(Body):
    reason: Reason


@router.get("/users/{id}", tags=["users"])
async def get_user(id: uuid.UUID, a: Act = allow("users", "view")):
    """API-IAM-002"""
    return ok(user_out(await _user(a, id)))


@router.get("/users/{id}/history", tags=["users"])
async def user_history(id: uuid.UUID, a: Act = allow("users", "view")):
    """API-IAM-005"""
    await _user(a, id)
    logs = (await a.db.execute(select(AuditLog).where(AuditLog.entity_type == "User", AuditLog.entity_id == str(id)).order_by(AuditLog.created_at))).scalars().all()
    return ok([{"action": x.action, "at": jsonable(x.created_at), "role_code": x.role_code, "status": None, "reason": x.reason} for x in logs])


@router.post("/users/{id}/disable", tags=["users"])
async def disable_user(id: uuid.UUID, body: Disable, a: Act = allow("users", "manage")):
    """API-IAM-003 / FR-002: access stops at once; sessions are revoked."""
    u = await _user(a, id)
    if u.id == a.cu.id:
        raise conflict("INVALID_STATE", "You cannot disable your own account", "អ្នកមិនអាចបិទគណនីខ្លួនឯងបានទេ")
    if u.role.code == "SUPER_ADMIN" and a.cu.role_code != "SUPER_ADMIN":
        raise forbidden("Only a super administrator may disable this account")
    if not u.is_active:
        raise conflict("INVALID_STATE", "The account is already disabled", "គណនីនេះត្រូវបានបិទរួចហើយ")
    u.is_active, u.disabled_at = False, clock.now()
    await a.db.execute(update(RefreshToken).where(RefreshToken.user_id == u.id).values(revoked=True).execution_options(synchronize_session=False))
    await a.audit("DISABLE", u, reason=body.reason)
    await a.db.commit()
    return ok(user_out(u))


# ================================================================ organizations
def org_scope(a: Act):
    """Own organization; staff see all; everyone may look up active cooperatives for a mandate."""
    if a.is_staff:
        return None
    mine = select(Membership.organization_id).where(Membership.user_id == a.cu.id)
    return or_(Organization.id.in_(mine), (Organization.kind == "COOPERATIVE") & Organization.active.is_(True))


async def org_view(a: Act, rows: Sequence[Organization]) -> list[dict[str, Any]]:
    mine = set((await a.db.execute(select(Membership.organization_id).where(Membership.user_id == a.cu.id))).scalars().all())
    out = []
    for o in rows:
        d = serialize(o)
        d["verified"] = o.verified_at is not None
        if not a.is_staff and o.id not in mine:
            d = {k: d[k] for k in ("id", "kind", "name_km", "name_en", "region", "active", "verified")}
        out.append(d)
    return out


orgs = Resource(router, "/organizations", Organization, "users", ("API-IAM-006", "API-IAM-008", "API-IAM-012"), org_scope, org_view,
                search=(Organization.name_en, Organization.name_km, Organization.region), filters=("kind", "active", "region"), sort=("name_en",))


class OrgEdit(Edit):
    name_en: Optional[Text1] = None
    name_km: Optional[Text1] = None
    region: Optional[str] = Field(default=None, min_length=1, max_length=80)
    base_currency: Optional[Currency] = None


class OptionalReason(Body):
    reason: Optional[str] = Field(default=None, max_length=500)


@router.post("/organizations", status_code=201, tags=["organizations"])
async def create_org(body: OrgNew, a: Act = allow("users", "create")):
    """API-IAM-007"""
    if (await a.db.execute(select(Organization.id).where(Organization.name_en == body.name_en, Organization.kind == body.kind))).first():
        raise conflict("DUPLICATE_ORGANIZATION", "An organization with this name already exists", "អង្គភាពឈ្មោះនេះមានរួចហើយ")
    o = Organization(**body.model_dump(), active=False, created_by=a.cu.id)
    a.db.add(o)
    return await orgs.done(a, o, "CREATE", kind=o.kind)


@router.patch("/organizations/{id}", tags=["organizations"])
async def edit_org(id: uuid.UUID, body: OrgEdit, a: Act = allow("users", "update")):
    """API-IAM-009. The kind is fixed after creation."""
    o = await orgs.lock(a, id)
    return await orgs.done(a, o, "UPDATE", changes=patch(o, body))


@router.post("/organizations/{id}/activate", tags=["organizations"])
async def activate_org(id: uuid.UUID, body: OptionalReason, a: Act = allow("users", "manage")):
    """API-IAM-010 / FR-003: individuals trade without a company check; the other kinds need approved evidence."""
    o = await orgs.lock(a, id)
    if o.active:
        raise conflict("INVALID_STATE", "The organization is already active", "អង្គភាពនេះសកម្មរួចហើយ")
    if o.kind != "INDIVIDUAL" and o.verified_at is None:
        raise conflict("VERIFICATION_REQUIRED", "Approve a verification for this organization first", "ត្រូវអនុម័តការផ្ទៀងផ្ទាត់អង្គភាពនេះជាមុន")
    o.active, o.suspended_at, o.suspend_reason = True, None, None
    return await orgs.done(a, o, "ACTIVATE", reason=body.reason)


@router.post("/organizations/{id}/suspend", tags=["organizations"])
async def suspend_org(id: uuid.UUID, body: Disable, a: Act = allow("users", "manage")):
    """API-IAM-011 / FR-004: blocks new trades only. Orders, holds and history stay readable."""
    o = await orgs.lock(a, id)
    if not o.active:
        raise conflict("INVALID_STATE", "The organization is not active", "អង្គភាពនេះមិនសកម្មទេ")
    o.active, o.suspended_at, o.suspend_reason = False, clock.now(), body.reason
    await alerts.queue(a.db, await alerts.members(a.db, o.id), kind="ORG_SUSPENDED", title=f"{o.name_en}: new trading is suspended", message=body.reason, entity=o)
    return await orgs.done(a, o, "SUSPEND", reason=body.reason)


# ================================================================ memberships
@router.get("/memberships/mine", tags=["memberships"])
async def my_memberships(cu: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Organizations the signed-in user may select (no extra permission: own data)."""
    return ok([
        {"id": str(o.id), "code": o.kind, "name_en": o.name_en, "name_km": o.name_km, "role_code": m.role_code, "active": o.active,
         "verified": o.verified_at is not None, "can_sell": o.kind in SELLER_KINDS, "ends_at": jsonable(m.ends_at)}
        for m, o in await active_memberships(db, cu.id)
    ])


async def membership_view(a: Act, rows: Sequence[Membership]) -> list[dict[str, Any]]:
    now = clock.now()
    out = []
    for m in rows:
        d = serialize(m)
        d["state"] = "ACTIVE" if m.starts_at <= now and (m.ends_at is None or now < m.ends_at) else ("SCHEDULED" if now < m.starts_at else "ENDED")
        out.append(d)
    return await add_labels(a.db, out)


memberships = Resource(router, "/memberships", Membership, "users", ("API-IAM-013", "API-IAM-015", "API-IAM-019"),
                       lambda a: None if a.is_staff else or_(Membership.user_id == a.cu.id, Membership.organization_id == a.org_id),
                       membership_view, search=(Membership.role_code,), filters=("organization_id", "user_id", "role_code"), sort=("starts_at", "ends_at"))


class MembershipNew(Body):
    user_id: uuid.UUID
    organization_id: uuid.UUID
    role_code: str
    starts_at: Optional[datetime] = None
    ends_at: Optional[datetime] = None


class MembershipEdit(Edit):
    role_code: Optional[str] = None
    ends_at: Optional[datetime] = None


class Assign(Body):
    role_code: str
    starts_at: Optional[datetime] = None
    ends_at: Optional[datetime] = None


def _check_duties(role_code: Optional[str], starts: datetime, ends: Optional[datetime]) -> None:
    if role_code is not None and role_code not in MEMBERSHIP_ROLES:
        raise invalid("INVALID_ROLE", "This role cannot be delegated inside an organization", "តួនាទីនេះមិនអាចផ្ទេរក្នុងអង្គភាពបានទេ")
    if ends is not None and ends <= starts:
        raise invalid("INVALID_WINDOW", "The end must be after the start", "ពេលបញ្ចប់ត្រូវនៅក្រោយពេលចាប់ផ្តើម")


@router.post("/memberships", status_code=201, tags=["memberships"])
async def create_membership(body: MembershipNew, a: Act = allow("users", "create")):
    """API-IAM-014"""
    starts, ends = utc(body.starts_at) if body.starts_at else clock.now(), utc(body.ends_at) if body.ends_at else None
    _check_duties(body.role_code, starts, ends)
    user = await a.find(User, body.user_id)
    await a.lock(Organization, body.organization_id)
    dup = select(Membership.id).where(Membership.user_id == user.id, Membership.organization_id == body.organization_id, or_(Membership.ends_at.is_(None), Membership.ends_at > clock.now()))
    if (await a.db.execute(dup)).first():
        raise conflict("DUPLICATE_MEMBERSHIP", "This user already has an open membership here", "អ្នកប្រើនេះមានសមាជិកភាពនៅទីនេះរួចហើយ")
    m = Membership(user_id=user.id, organization_id=body.organization_id, role_code=body.role_code, starts_at=starts, ends_at=ends, created_by=a.cu.id)
    a.db.add(m)
    return await memberships.done(a, m, "CREATE", role_code=m.role_code)


@router.patch("/memberships/{id}", tags=["memberships"])
async def edit_membership(id: uuid.UUID, body: MembershipEdit, a: Act = allow("users", "update")):
    """API-IAM-016"""
    m = await memberships.lock(a, id)
    _check_duties(body.role_code, m.starts_at, utc(body.ends_at) if body.ends_at else None)
    if "role_code" in body.model_fields_set and body.role_code is None:
        raise invalid("INVALID_ROLE", "Choose a role")
    return await memberships.done(a, m, "UPDATE", changes=patch(m, body))


@router.post("/memberships/{id}/assign", tags=["memberships"])
async def assign_membership(id: uuid.UUID, body: Assign, a: Act = allow("users", "manage")):
    """API-IAM-017 / FR-005"""
    m = await memberships.lock(a, id)
    if m.ends_at is not None and m.ends_at <= clock.now():
        raise conflict("INVALID_STATE", "This membership has ended. Create a new one.", "សមាជិកភាពនេះបានបញ្ចប់ហើយ។ សូមបង្កើតថ្មី។")
    starts, ends = utc(body.starts_at) if body.starts_at else m.starts_at, utc(body.ends_at) if body.ends_at else None
    _check_duties(body.role_code, starts, ends)
    m.role_code, m.starts_at, m.ends_at = body.role_code, starts, ends
    return await memberships.done(a, m, "ASSIGN", role_code=m.role_code, ends_at=ends)


@router.post("/memberships/{id}/revoke", tags=["memberships"])
async def revoke_membership(id: uuid.UUID, body: Disable, a: Act = allow("users", "manage")):
    """API-IAM-018 / FR-006"""
    m = await memberships.lock(a, id)
    if m.ends_at is not None and m.ends_at <= clock.now():
        raise conflict("INVALID_STATE", "This membership has already ended", "សមាជិកភាពនេះបានបញ្ចប់រួចហើយ")
    m.ends_at = clock.now()
    return await memberships.done(a, m, "REVOKE", reason=body.reason)


# ================================================================ verifications
def may_see_evidence(a: Act, v: Verification) -> bool:
    return a.cu.role_code in REVIEWER_ROLES or a.cu.id in (v.created_by, v.submitted_by)


async def verification_view(a: Act, rows: Sequence[Verification]) -> list[dict[str, Any]]:
    return await add_labels(a.db, [serialize(v, () if may_see_evidence(a, v) else ("evidence_ref",)) for v in rows])


verifications = Resource(router, "/verifications", Verification, "users", ("API-IAM-020", "API-IAM-022", "API-IAM-026"),
                         lambda a: None if a.is_staff else Verification.organization_id == a.org_id, verification_view,
                         search=(Verification.doc_no, Verification.reason), filters=("status", "organization_id"), sort=("doc_no", "expires_on"))


class VerificationNew(Body):
    organization_id: uuid.UUID
    evidence_ref: str = Field(min_length=3, max_length=255)
    expires_on: Optional[date] = None


class VerificationEdit(Edit):
    evidence_ref: Optional[str] = Field(default=None, min_length=3, max_length=255)
    expires_on: Optional[date] = None


class Versioned(Body):
    row_version: Optional[int] = None


class Decide(Body):
    decision: str = Field(pattern="^(APPROVE|REJECT)$")
    reason: Optional[str] = Field(default=None, max_length=500)
    expires_on: Optional[date] = None


@router.post("/verifications", status_code=201, tags=["verifications"])
async def create_verification(body: VerificationNew, a: Act = allow("users", "create")):
    """API-IAM-021"""
    org = await a.lock(Organization, body.organization_id)
    if (await a.db.execute(select(Verification.id).where(Verification.organization_id == org.id, Verification.status.in_(("DRAFT", "SUBMITTED"))))).first():
        raise conflict("DUPLICATE_VERIFICATION", "A verification is already open for this organization", "មានការផ្ទៀងផ្ទាត់កំពុងដំណើរការរួចហើយ")
    v = Verification(doc_no=await next_doc_no(a.db, "VER"), status="DRAFT", **body.model_dump(), created_by=a.cu.id)
    a.db.add(v)
    return await verifications.done(a, v, "CREATE")


@router.patch("/verifications/{id}", tags=["verifications"])
async def edit_verification(id: uuid.UUID, body: VerificationEdit, a: Act = allow("users", "update")):
    """API-IAM-023"""
    v = await verifications.lock(a, id)
    if v.status != "DRAFT":
        raise conflict("INVALID_STATE", "Only a draft can be edited", "អាចកែបានតែសេចក្តីព្រាងប៉ុណ្ណោះ")
    patch(v, body)
    return await verifications.done(a, v, "UPDATE")


@router.post("/verifications/{id}/submit", tags=["verifications"])
async def submit_verification(id: uuid.UUID, body: Versioned, a: Act = allow("users", "manage")):
    """API-IAM-024"""
    v = await verifications.lock(a, id)
    check_version(v, body.row_version)
    assert_transition(VERIFICATION_TRANSITIONS, v.status, "SUBMITTED", "Verification")
    v.status, v.submitted_by = "SUBMITTED", a.cu.id
    return await verifications.done(a, v, "SUBMIT")


@router.post("/verifications/{id}/decide", tags=["verifications"])
async def decide_verification(id: uuid.UUID, body: Decide, a: Act = allow("users", "manage")):
    """API-IAM-025 / FR-008: an assigned reviewer who neither prepared the evidence nor belongs to the applicant."""
    if a.cu.role_code not in REVIEWER_ROLES:
        raise forbidden("Only an assigned reviewer may decide a verification")
    v = await verifications.lock(a, id)
    org = await a.lock(Organization, v.organization_id)
    own = (await a.db.execute(select(Membership.id).where(Membership.organization_id == org.id, Membership.user_id == a.cu.id))).first()
    if own or a.cu.id in (v.created_by, v.submitted_by):
        raise forbidden("The applicant or submitter cannot decide this verification")
    target = "APPROVED" if body.decision == "APPROVE" else "REJECTED"
    assert_transition(VERIFICATION_TRANSITIONS, v.status, target, "Verification")
    if target == "REJECTED" and not body.reason:
        raise invalid("REASON_REQUIRED", "Enter a reason for the rejection", "សូមបញ្ចូលមូលហេតុនៃការបដិសេធ")
    expires = body.expires_on or v.expires_on
    if target == "APPROVED" and expires is not None and expires <= clock.today():
        raise invalid("INVALID_WINDOW", "The expiry date must be in the future", "កាលបរិច្ឆេទផុតកំណត់ត្រូវនៅថ្ងៃអនាគត")
    v.status, v.review_by, v.reason, v.expires_on = target, a.cu.id, body.reason, expires
    if target == "APPROVED":
        org.verified_at = clock.now()
        await a.db.execute(update(Farm).where(Farm.organization_id == org.id).values(verified=True).execution_options(synchronize_session=False))
    await alerts.queue(a.db, await alerts.members(a.db, org.id), kind="VERIFICATION", title=f"Verification {v.doc_no}: {target.lower()}", message=body.reason or "", entity=v)
    return await verifications.done(a, v, "DECIDE", reason=body.reason)


# ================================================================ private evidence files
ALLOWED = {"image/jpeg": b"\xff\xd8\xff", "image/png": b"\x89PNG", "image/webp": b"RIFF", "application/pdf": b"%PDF"}
MAX_BYTES = 10 * 1024 * 1024


async def read_upload(file: UploadFile, images_only: bool = False) -> bytes:
    data = await file.read(MAX_BYTES + 1)
    magic = ALLOWED.get(file.content_type or "")
    if magic is None or not data.startswith(magic) or (images_only and file.content_type == "application/pdf"):
        raise invalid("INVALID_FILE", "Upload a JPEG, PNG or WebP image" + ("" if images_only else ", or a PDF"), "ប្រភេទឯកសារមិនត្រឹមត្រូវ")
    if len(data) > MAX_BYTES:
        raise invalid("FILE_TOO_LARGE", "The file limit is 10 MB", "ឯកសារធំបំផុតគឺ 10 MB")
    return data


@router.post("/evidence", status_code=201, tags=["evidence"])
async def upload_evidence(file: UploadFile = File(...), purpose: str = Form("EVIDENCE", pattern="^[A-Z_]{3,30}$"),
                          cu: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Stores a private file and returns the reference used by evidence_ref / photo_ref fields."""
    data = await read_upload(file)
    key = f"private/{uuid.uuid4().hex}"
    backend = await store_object(key, data, file.content_type or "")
    att = Attachment(entity_type=purpose, file_name=(file.filename or "file")[:200], content_type=file.content_type or "", size_bytes=len(data),
                     storage_backend=backend, object_key=key, created_by=cu.id)
    db.add(att)
    await db.commit()
    return ok({"ref": f"evidence:{att.id}", "file_name": att.file_name, "size_bytes": att.size_bytes, "checksum": hashlib.sha256(data).hexdigest()})


@router.get("/evidence/{id}", tags=["evidence"])
async def download_evidence(id: uuid.UUID, cu: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """FR-007 / SEC-02: see services/evidence.py for who may read."""
    att = (await db.execute(select(Attachment).where(Attachment.id == id))).scalar_one_or_none()
    if att is None or not await evidence.may_read(db, cu, att):
        raise unavailable()
    data = await load_object(att.object_key, att.storage_backend)
    if data is None:
        raise unavailable()
    return Response(data, media_type=att.content_type, headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff", "Content-Disposition": "inline"})
