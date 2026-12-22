"""SEC-13: certificates of a farm. A seller submits the evidence and a marketplace reviewer decides about the badge."""
from datetime import date
from typing import Any, Optional, Sequence
import uuid

from fastapi import APIRouter
from pydantic import Field
from sqlalchemy import select

from app.api.v1.farming import farm_authority
from app.core import clock
from app.core.act import Act, allow, invalid
from app.core.exceptions import conflict, forbidden
from app.core.rbac import REVIEWER_ROLES
from app.models.access import Membership
from app.models.farming import CERTIFICATION_TRANSITIONS, Certification, Crop, Farm
from app.services import alerts
from app.services.capacity import my_farm_ids
from app.services.common import assert_transition
from app.services.resource import Body, Reason, Resource, add_labels, next_doc_no, serialize

router = APIRouter()


async def view(a: Act, rows: Sequence[Certification]) -> list[dict[str, Any]]:
    may_see = a.cu.role_code in REVIEWER_ROLES
    return await add_labels(a.db, [serialize(c, () if may_see or c.submitted_by == a.cu.id else ("evidence_ref",)) for c in rows])


certifications = Resource(router, "/certifications", Certification, "listings", ("List certificates", "Read a certificate", "History of a certificate"),
                          lambda a: None if a.is_staff else Certification.farm_id.in_(my_farm_ids(a.org_id)), view,
                          search=(Certification.doc_no, Certification.scheme, Certification.certificate_no, Certification.issuer),
                          filters=("status", "farm_id", "crop_id"), sort=("doc_no", "valid_until"))


class CertificationNew(Body):
    farm_id: uuid.UUID
    crop_id: uuid.UUID
    scheme: str = Field(min_length=2, max_length=80, description="For example: CamGAP, organic")
    certificate_no: str = Field(min_length=2, max_length=80)
    issuer: str = Field(min_length=2, max_length=150)
    valid_from: date
    valid_until: date
    evidence_ref: str = Field(pattern="^evidence:[0-9a-fA-F-]{36}$", description="The uploaded certificate")


class Decide(Body):
    decision: str = Field(pattern="^(APPROVE|REJECT)$")
    reason: Optional[str] = Field(default=None, max_length=500)


class Revoke(Body):
    reason: Reason


@router.post("/certifications", status_code=201, tags=["certifications"])
async def submit(body: CertificationNew, a: Act = allow("listings", "create")):
    farm = await a.find(Farm, body.farm_id)
    await farm_authority(a, farm, body.crop_id)
    await a.find(Crop, body.crop_id)
    if not body.valid_from <= body.valid_until or body.valid_until < clock.today():
        raise invalid("INVALID_WINDOW", "The certificate must still be valid, and its end must come after its start", "វិញ្ញាបនបត្រត្រូវនៅមានសុពលភាព ហើយថ្ងៃបញ្ចប់ត្រូវនៅក្រោយថ្ងៃចាប់ផ្តើម")
    same = (Certification.farm_id == farm.id, Certification.crop_id == body.crop_id, Certification.scheme == body.scheme, Certification.certificate_no == body.certificate_no, Certification.status.in_(("SUBMITTED", "APPROVED")))
    if (await a.db.execute(select(Certification.id).where(*same))).first():
        raise conflict("DUPLICATE_CERTIFICATE", "This certificate is already submitted", "វិញ្ញាបនបត្រនេះបានដាក់ស្នើរួចហើយ")
    c = Certification(doc_no=await next_doc_no(a.db, "CER"), status="SUBMITTED", submitted_by=a.cu.id, created_by=a.cu.id, **body.model_dump())
    a.db.add(c)
    return await certifications.done(a, c, "SUBMIT")


async def _reviewer(a: Act, c: Certification) -> None:
    """The same rule as FR-008: nobody decides about a badge of their own farm."""
    if a.cu.role_code not in REVIEWER_ROLES:
        raise forbidden("Only an assigned reviewer may decide about a badge")
    farm = await a.find(Farm, c.farm_id)
    own = (await a.db.execute(select(Membership.id).where(Membership.organization_id == farm.organization_id, Membership.user_id == a.cu.id))).first()
    if own or a.cu.id == c.submitted_by:
        raise forbidden("The applicant cannot decide about this badge")


async def _tell(a: Act, c: Certification, message: str) -> None:
    await alerts.queue(a.db, [c.submitted_by], kind="CERTIFICATION", title=f"Certificate {c.certificate_no}: {c.status.lower()}", message=message, href=f"/far/certifications?open={c.id}", entity=c)


@router.post("/certifications/{id}/decide", tags=["certifications"])
async def decide(id: uuid.UUID, body: Decide, a: Act = allow("listings", "manage")):
    c = await certifications.lock(a, id)
    await _reviewer(a, c)
    target = "APPROVED" if body.decision == "APPROVE" else "REJECTED"
    assert_transition(CERTIFICATION_TRANSITIONS, c.status, target, "Certification")
    if target == "REJECTED" and not body.reason:
        raise invalid("REASON_REQUIRED", "Enter a reason for the rejection", "សូមបញ្ចូលមូលហេតុនៃការបដិសេធ")
    if target == "APPROVED" and c.valid_until < clock.today():
        raise invalid("INVALID_WINDOW", "This certificate is no longer valid", "វិញ្ញាបនបត្រនេះលែងមានសុពលភាពហើយ")
    c.status, c.review_by, c.reason = target, a.cu.id, body.reason
    await _tell(a, c, body.reason or "")
    return await certifications.done(a, c, "DECIDE", reason=body.reason)


@router.post("/certifications/{id}/revoke", tags=["certifications"])
async def revoke(id: uuid.UUID, body: Revoke, a: Act = allow("listings", "manage")):
    """The badge disappears from all lots at once."""
    c = await certifications.lock(a, id)
    await _reviewer(a, c)
    assert_transition(CERTIFICATION_TRANSITIONS, c.status, "REVOKED", "Certification")
    c.status, c.review_by, c.reason = "REVOKED", a.cu.id, body.reason
    await _tell(a, c, body.reason)
    return await certifications.done(a, c, "REVOKE", reason=body.reason)
