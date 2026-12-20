"""M14 Reputation and case management: reviews, scores, complaints, appeals."""
from decimal import Decimal
from typing import Any, Optional, Sequence
import uuid

from fastapi import APIRouter
from pydantic import Field
from sqlalchemy import and_, func, or_, select

from app.api.v1.farming import Empty
from app.core import clock
from app.core.act import Act, allow, check_version, invalid, mandate_invalid, unavailable
from app.core.exceptions import conflict
from app.models.access import Organization
from app.models.market import Listing
from app.models.oversight import APPEAL_TRANSITIONS, COMPLAINT_TRANSITIONS, Appeal, Complaint, Review, Score
from app.models.trade import Order
from app.services import alerts
from app.services import fulfilment_service as ffs
from app.services.common import assert_transition
from app.services.resource import Body, Edit, Reason, Resource, add_labels, next_doc_no, serialize

router = APIRouter()
Evidence = Field(default=None, min_length=3, max_length=255)


# ================================================================ scores
async def recalculate(a: Act, organization_id: uuid.UUID) -> Score:
    """FR-115 / FR-116: visible reviews only. Without reviews the average stays empty, not zero."""
    await a.db.flush()
    n, points = (await a.db.execute(select(func.count(Review.id), func.coalesce(func.sum(Review.stars), 0)).where(Review.target_id == organization_id, Review.moderation_state == "VISIBLE"))).one()
    s = (await a.db.execute(select(Score).where(Score.organization_id == organization_id).with_for_update())).scalar_one_or_none()
    if s is None:
        s = Score(organization_id=organization_id, created_by=a.cu.id)
        a.db.add(s)
    s.eligible_count, s.sum_points, s.cutoff = n, int(points), clock.now()
    s.average = (Decimal(int(points)) / n).quantize(Decimal("0.00000001")) if n else None
    await a.audit("CALCULATE", s, average=s.average, eligible_count=n)
    return s


async def score_view(a: Act, rows: Sequence[Score]) -> list[dict[str, Any]]:
    return await add_labels(a.db, [{**serialize(s), "stars": f"{s.average:.2f}" if s.average is not None else None, "is_mine": s.organization_id == a.org_id} for s in rows])


scores = Resource(router, "/scores", Score, "reputation", ("API-RAT-008", "API-RAT-010", "API-RAT-014"), lambda a: None, score_view, filters=("organization_id",), sort=("average", "eligible_count"), default_sort="-average")


class ScoreNew(Body):
    organization_id: uuid.UUID


@router.post("/scores", status_code=201, tags=["scores"])
async def create_score(body: ScoreNew, a: Act = allow("reputation", "create")):
    """API-RAT-009"""
    org = await a.find(Organization, body.organization_id)
    if (await a.db.execute(select(Score.id).where(Score.organization_id == org.id))).first():
        raise conflict("DUPLICATE_SCORE", "This organization already has a score record", "អង្គភាពនេះមានកំណត់ត្រាពិន្ទុរួចហើយ")
    return await scores.done(a, await recalculate(a, org.id), "CREATE")


@router.patch("/scores/{id}", tags=["scores"])
async def edit_score(id: uuid.UUID, body: dict[str, Any], a: Act = allow("reputation", "update")):
    """API-RAT-011: a score is only ever calculated."""
    await scores.visible(a, id)
    raise conflict("INVALID_STATE", "Scores are calculated from reviews and cannot be edited", "ពិន្ទុត្រូវបានគណនាពីការវាយតម្លៃ ហើយមិនអាចកែបានទេ")


@router.post("/scores/{id}/calculate", tags=["scores"])
async def calculate_score(id: uuid.UUID, body: Empty, a: Act = allow("reputation", "manage")):
    """API-RAT-012"""
    s = await recalculate(a, (await scores.visible(a, id)).organization_id)
    await a.db.commit()
    return {"success": True, "data": await scores.one(a, s)}


@router.post("/scores/{id}/refresh", tags=["scores"])
async def refresh_score(id: uuid.UUID, body: Empty, a: Act = allow("reputation", "manage")):
    """API-RAT-013"""
    s = await recalculate(a, (await scores.visible(a, id)).organization_id)
    await a.db.commit()
    return {"success": True, "data": await scores.one(a, s)}


# ================================================================ reviews
def review_scope(a: Act):
    """FR-114: a hidden review is visible to its author and to moderators only."""
    if a.is_staff:
        return None
    return or_(Review.moderation_state == "VISIBLE", Review.author_org_id == a.org_id) if a.org_id else Review.moderation_state == "VISIBLE"


async def review_view(a: Act, rows: Sequence[Review]) -> list[dict[str, Any]]:
    out = []
    for r in rows:
        mine = a.org_id is not None and r.author_org_id == a.org_id
        out.append({**serialize(r, () if a.is_staff or mine else ("author_id", "order_id", "moderated_by", "created_by", "updated_by")), "is_mine": mine})
    return await add_labels(a.db, out)


reviews = Resource(router, "/reviews", Review, "reputation", ("API-RAT-001", "API-RAT-003", "API-RAT-007"), review_scope, review_view,
                   search=(Review.text,), filters=("target_id", "order_id", "moderation_state", "stars"), sort=("submitted_at", "stars"))
Stars = Field(ge=1, le=5)


class ReviewNew(Body):
    order_id: uuid.UUID
    stars: int = Stars
    text: Optional[str] = Field(default=None, max_length=1000)


class ReviewEdit(Edit):
    stars: Optional[int] = Field(default=None, ge=1, le=5)
    text: Optional[str] = Field(default=None, max_length=1000)


class Moderate(Body):
    action: str = Field(pattern="^(HIDE|RESTORE)$")
    reason: Reason


@router.post("/reviews", status_code=201, tags=["reviews"])
async def create_review(body: ReviewNew, a: Act = allow("reputation", "create")):
    """API-RAT-002 / FR-113: each side of a completed trade rates the other side once."""
    o = await a.find(Order, body.order_id, or_(Order.buyer_id == a.org_id, Order.seller_id == a.org_id))
    mine = a.party(o.buyer_id, o.seller_id)
    if o.status != "COMPLETED":
        raise conflict("TRADE_NOT_COMPLETED", "You can rate the trade after it is completed", "អ្នកអាចវាយតម្លៃបានបន្ទាប់ពីជំនួញត្រូវបានបញ្ចប់", {"current": o.status})
    if (await a.db.execute(select(Review.id).where(Review.order_id == o.id, Review.author_org_id == mine))).first():
        raise conflict("DUPLICATE_REVIEW", "Your organization already rated this order", "អង្គភាពរបស់អ្នកបានវាយតម្លៃការបញ្ជាទិញនេះរួចហើយ")
    r = Review(order_id=o.id, author_id=a.cu.id, author_org_id=mine, target_id=o.seller_id if mine == o.buyer_id else o.buyer_id, stars=body.stars, text=body.text, created_by=a.cu.id)
    a.db.add(r)
    return await reviews.done(a, r, "CREATE")


async def _own_review(a: Act, id: uuid.UUID) -> Review:
    r = await reviews.lock(a, id)
    a.party(r.author_org_id, message="Only the author may change the review")
    if r.moderation_state != "DRAFT":
        raise conflict("INVALID_STATE", "A submitted review cannot change", "ការវាយតម្លៃដែលបានដាក់ស្នើមិនអាចកែបានទេ", {"current": r.moderation_state})
    return r


@router.patch("/reviews/{id}", tags=["reviews"])
async def edit_review(id: uuid.UUID, body: ReviewEdit, a: Act = allow("reputation", "create")):
    """API-RAT-004: the author's draft. Uses the create grant, because the author has no update grant."""
    r = await _own_review(a, id)
    check_version(r, body.row_version)
    r.stars, r.text = body.stars or r.stars, body.text if body.text is not None else r.text
    return await reviews.done(a, r, "UPDATE")


@router.post("/reviews/{id}/submit", tags=["reviews"])
async def submit_review(id: uuid.UUID, body: Empty, a: Act = allow("reputation", "manage")):
    """API-RAT-005 / FR-113"""
    r = await _own_review(a, id)
    r.moderation_state, r.submitted_at = "VISIBLE", clock.now()
    await recalculate(a, r.target_id)
    await alerts.queue(a.db, await alerts.members(a.db, r.target_id), kind="REVIEW", title=f"New review: {r.stars} of 5", message=r.text or "", href=f"/rat/reviews?open={r.id}", entity=r)
    return await reviews.done(a, r, "SUBMIT", stars=r.stars)


@router.post("/reviews/{id}/moderate", tags=["reviews"])
async def moderate_review(id: uuid.UUID, body: Moderate, a: Act = allow("reputation", "manage")):
    """API-RAT-006 / FR-114: the evidence stays; only the public profile and the score change."""
    if a.cu.role_code not in ("MARKETPLACE_MODERATOR", "SUPER_ADMIN"):
        raise mandate_invalid("Only a moderator may moderate reviews")
    r = await reviews.lock(a, id)
    target = "HIDDEN" if body.action == "HIDE" else "VISIBLE"
    if r.moderation_state == "DRAFT" or r.moderation_state == target:
        raise conflict("INVALID_STATE", f"The review is already {r.moderation_state.lower()}", "ការវាយតម្លៃស្ថិតក្នុងស្ថានភាពនេះរួចហើយ", {"current": r.moderation_state})
    r.moderation_state, r.moderated_by, r.moderation_reason = target, a.cu.id, body.reason
    await recalculate(a, r.target_id)
    return await reviews.done(a, r, body.action, reason=body.reason, moderation_state=target)


# ================================================================ complaints
def complaint_scope(a: Act):
    """FR-117: private to the reporter and the reviewers. The reported party sees a decision against it (FR-119)."""
    if a.is_staff:
        return None
    return or_(Complaint.reporter_id == a.cu.id, and_(Complaint.target_org_id == a.org_id, Complaint.status == "CLOSED", Complaint.action != "NONE"))


async def complaint_view(a: Act, rows: Sequence[Complaint]) -> list[dict[str, Any]]:
    appealed = {i for (i,) in (await a.db.execute(select(Appeal.complaint_id).where(Appeal.complaint_id.in_([r.id for r in rows])))).all()} if rows else set()
    out = []
    for r in rows:
        against_me = not a.is_staff and r.reporter_id != a.cu.id
        d = serialize(r, ("reporter_id", "reporter_org_id", "evidence_ref", "description", "created_by", "updated_by") if against_me else ())
        d.update(is_owner=r.owner_id == a.cu.id, against_me=against_me, can_appeal=against_me and r.id not in appealed)
        out.append(d)
    return await add_labels(a.db, out)


complaints = Resource(router, "/complaints", Complaint, "reputation", ("API-RAT-015", "API-RAT-016", "API-RAT-019"), complaint_scope, complaint_view,
                      search=(Complaint.doc_no, Complaint.target_ref), filters=("status", "category", "owner_id", "target_org_id", "action"), sort=("doc_no", "closed_at"))


class ComplaintOpen(Body):
    category: str = Field(pattern="^(FALSE_AVAILABILITY|IDENTITY_ABUSE|MISLEADING_PRICE)$")
    description: str = Field(min_length=10, max_length=2000)
    listing_id: Optional[uuid.UUID] = None
    order_id: Optional[uuid.UUID] = None
    target_org_id: Optional[uuid.UUID] = None
    evidence_ref: Optional[str] = Evidence


class ComplaintClose(Body):
    step: str = Field(default="CLOSE", pattern="^(REVIEW|CLOSE)$")
    action: Optional[str] = Field(default=None, pattern="^(NONE|WARNING|SUSPEND)$")
    outcome: Optional[str] = Field(default=None, max_length=2000)


@router.post("/complaints/open", tags=["complaints"])
async def open_complaint(body: ComplaintOpen, a: Act = allow("reputation", "manage")):
    """API-RAT-018 / FR-117: a private case number and a named, independent reviewer."""
    if body.listing_id:
        x = await a.find(Listing, body.listing_id, or_(Listing.status != "DRAFT", Listing.seller_id == a.org_id))
        target, ref = x.seller_id, f"listing:{x.doc_no}"
    elif body.order_id:
        o = await a.find(Order, body.order_id, or_(Order.buyer_id == a.org_id, Order.seller_id == a.org_id))
        target, ref = o.seller_id if o.buyer_id == a.org_id else o.buyer_id, f"order:{o.doc_no}"
    elif body.target_org_id:
        org = await a.find(Organization, body.target_org_id)
        target, ref = org.id, f"organization:{org.id}"
    else:
        raise invalid("TARGET_REQUIRED", "Choose the listing, order or organization you report", "សូមជ្រើសរើសការប្រកាសលក់ ការបញ្ជាទិញ ឬអង្គភាពដែលអ្នករាយការណ៍")
    if target == a.org_id:
        raise invalid("SELF_REPORT", "You cannot report your own organization", "អ្នកមិនអាចរាយការណ៍អង្គភាពរបស់ខ្លួនឯងបានទេ")
    c = Complaint(doc_no=await next_doc_no(a.db, "CMP"), status="OPEN", reporter_id=a.cu.id, reporter_org_id=a.org_id, target_ref=ref, target_org_id=target, category=body.category, description=body.description, evidence_ref=body.evidence_ref,
                  owner_id=await ffs.case_owner(a.db, [x for x in (target, a.org_id) if x], {a.cu.id}), created_by=a.cu.id)
    a.db.add(c)
    await a.db.flush()
    await alerts.queue(a.db, [c.owner_id], kind="COMPLAINT", title=f"{c.doc_no}: new report to review", message=c.category.replace("_", " ").title(), href=f"/rat/complaints?open={c.id}", entity=c)
    return await complaints.done(a, c, "OPEN", category=c.category)


@router.post("/complaints/{id}/close", tags=["complaints"])
async def close_complaint(id: uuid.UUID, body: ComplaintClose, a: Act = allow("reputation", "manage")):
    """API-RAT-017 / FR-118: an action and a written outcome, both."""
    c = await complaints.lock(a, id)
    if c.owner_id != a.cu.id:
        raise mandate_invalid("Only the named reviewer may decide this case", "មានតែអ្នកពិនិត្យដែលមានឈ្មោះប៉ុណ្ណោះអាចសម្រេចករណីនេះបាន")
    if body.step == "REVIEW":
        assert_transition(COMPLAINT_TRANSITIONS, c.status, "REVIEWING", "Complaint")
        c.status = "REVIEWING"
        return await complaints.done(a, c, "REVIEW")
    if not body.action or len((body.outcome or "").strip()) < 3:
        raise invalid("OUTCOME_REQUIRED", "Record the action and the outcome before closing", "សូមកត់ត្រាសកម្មភាព និងលទ្ធផលមុនពេលបិទ")
    if c.status == "OPEN":
        c.status = "REVIEWING"
        await a.audit("REVIEW", c)
    assert_transition(COMPLAINT_TRANSITIONS, c.status, "CLOSED", "Complaint")
    c.status, c.action, c.outcome, c.closed_at = "CLOSED", body.action, body.outcome, clock.now()
    if c.action == "SUSPEND":
        org = await a.lock(Organization, c.target_org_id)
        org.active, org.suspended_at, org.suspend_reason = False, clock.now(), f"{c.doc_no}: {c.outcome}"
        await a.audit("SUSPEND", org, reason=org.suspend_reason)
    if c.action != "NONE":
        await alerts.queue(a.db, await alerts.members(a.db, c.target_org_id), kind="RESTRICTION", title=f"{c.doc_no}: {'new trading is suspended' if c.action == 'SUSPEND' else 'warning'}", message=f"{c.outcome} You may appeal this decision.", href=f"/rat/complaints?open={c.id}", entity=c)
    await alerts.queue(a.db, [c.reporter_id], kind="COMPLAINT", title=f"{c.doc_no}: your report was decided", href=f"/rat/complaints?open={c.id}", entity=c)
    return await complaints.done(a, c, "CLOSE", reason=c.outcome, decision=c.action)


# ================================================================ appeals
def appeal_scope(a: Act):
    return None if a.is_staff else or_(Appeal.requester_id == a.cu.id, Appeal.requester_org_id == a.org_id)


async def appeal_view(a: Act, rows: Sequence[Appeal]) -> list[dict[str, Any]]:
    return await add_labels(a.db, [{**serialize(r), "is_reviewer": r.reviewer_id == a.cu.id, "is_mine": r.requester_org_id == a.org_id} for r in rows])


appeals = Resource(router, "/appeals", Appeal, "reputation", ("API-RAT-020", "API-RAT-022", "API-RAT-026"), appeal_scope, appeal_view,
                   search=(Appeal.doc_no, Appeal.reason), filters=("status", "complaint_id", "reviewer_id"), sort=("doc_no", "decided_at"))


class AppealNew(Body):
    complaint_id: uuid.UUID
    reason: str = Field(min_length=10, max_length=2000)


class AppealEdit(Edit):
    reason: str = Field(min_length=10, max_length=2000)


class AppealDecide(Body):
    decision: str = Field(pattern="^(UPHELD|OVERTURNED)$")
    outcome: str = Field(min_length=3, max_length=2000)


@router.post("/appeals", status_code=201, tags=["appeals"])
async def create_appeal(body: AppealNew, a: Act = allow("reputation", "create")):
    """API-RAT-021 / FR-119: the restricted party, once per decision."""
    c = await a.find(Complaint, body.complaint_id, Complaint.target_org_id == a.require_org(), Complaint.status == "CLOSED")
    if c.action == "NONE":
        raise unavailable()
    if (await a.db.execute(select(Appeal.id).where(Appeal.complaint_id == c.id))).first():
        raise conflict("DUPLICATE_APPEAL", "This decision was already appealed", "សេចក្តីសម្រេចនេះបានប្តឹងឧទ្ធរណ៍រួចហើយ")
    p = Appeal(doc_no=await next_doc_no(a.db, "APL"), status="DRAFT", complaint_id=c.id, requester_id=a.cu.id, requester_org_id=a.org_id, reason=body.reason, created_by=a.cu.id)
    a.db.add(p)
    return await appeals.done(a, p, "CREATE")


@router.patch("/appeals/{id}", tags=["appeals"])
async def edit_appeal(id: uuid.UUID, body: AppealEdit, a: Act = allow("reputation", "create")):
    """API-RAT-023: the requester's draft."""
    p = await appeals.lock(a, id)
    a.party(p.requester_org_id, message="Only the requester may edit the appeal")
    if p.status != "DRAFT":
        raise conflict("INVALID_STATE", "A submitted appeal cannot change", "បណ្តឹងឧទ្ធរណ៍ដែលបានដាក់ស្នើមិនអាចកែបានទេ", {"current": p.status})
    check_version(p, body.row_version)
    p.reason = body.reason
    return await appeals.done(a, p, "UPDATE")


@router.post("/appeals/{id}/submit", tags=["appeals"])
async def submit_appeal(id: uuid.UUID, body: Empty, a: Act = allow("reputation", "manage")):
    """API-RAT-024 / FR-120: the reviewer is never the person who decided the case."""
    p = await appeals.lock(a, id)
    a.party(p.requester_org_id, message="Only the requester may submit the appeal")
    assert_transition(APPEAL_TRANSITIONS, p.status, "SUBMITTED", "Appeal")
    c = await a.find(Complaint, p.complaint_id)
    p.reviewer_id = await ffs.case_owner(a.db, [x for x in (c.target_org_id, c.reporter_org_id) if x], {c.owner_id, c.reporter_id})
    p.status = "SUBMITTED"
    await alerts.queue(a.db, [p.reviewer_id], kind="APPEAL", title=f"{p.doc_no}: appeal to review", message=p.reason, href=f"/rat/appeals?open={p.id}", entity=p)
    return await appeals.done(a, p, "SUBMIT")


@router.post("/appeals/{id}/decide", tags=["appeals"])
async def decide_appeal(id: uuid.UUID, body: AppealDecide, a: Act = allow("reputation", "manage")):
    """API-RAT-025 / FR-120"""
    p = await appeals.lock(a, id)
    c = await a.find(Complaint, p.complaint_id)
    if a.cu.id == c.owner_id:
        raise mandate_invalid("The original reviewer cannot decide the appeal", "អ្នកពិនិត្យដើមមិនអាចសម្រេចបណ្តឹងឧទ្ធរណ៍បានទេ")
    if p.reviewer_id != a.cu.id:
        raise mandate_invalid("Only the named reviewer may decide this appeal", "មានតែអ្នកពិនិត្យដែលមានឈ្មោះប៉ុណ្ណោះអាចសម្រេចបាន")
    assert_transition(APPEAL_TRANSITIONS, p.status, "DECIDED", "Appeal")
    p.status, p.decision, p.outcome, p.decided_at = "DECIDED", body.decision, body.outcome, clock.now()
    if p.decision == "OVERTURNED" and c.action == "SUSPEND":
        org = await a.lock(Organization, c.target_org_id)
        # Another restriction of the same organization stays in force.
        if (org.suspend_reason or "").startswith(f"{c.doc_no}:"):
            org.active, org.suspended_at, org.suspend_reason = True, None, None
            await a.audit("ACTIVATE", org, reason=f"{p.doc_no}: {p.outcome}")
    await alerts.queue(a.db, await alerts.members(a.db, p.requester_org_id), kind="APPEAL", title=f"{p.doc_no}: the decision was {p.decision.lower()}", message=p.outcome, href=f"/rat/appeals?open={p.id}", entity=p)
    return await appeals.done(a, p, "DECIDE", reason=p.outcome, decision=p.decision)


__all__ = ["router"]
