"""M11 Grading and quantity acceptance: inspections, findings, decisions, disputes."""
from typing import Any, Optional, Sequence
import uuid

from fastapi import APIRouter
from pydantic import Field
from sqlalchemy import func, or_, select

from app.api.v1.farming import Empty
from app.api.v1.orders import order_scope, orders
from app.core import clock
from app.core.act import Act, allow, check_version, invalid, mandate_invalid
from app.core.exceptions import conflict, forbidden
from app.models.fulfilment import DISPUTE_TRANSITIONS, INSPECTION_TRANSITIONS, Decision, Dispute, Finding, Inspection
from app.models.harvest import Lot
from app.models.kf_base import ZERO
from app.models.trade import ORDER_TRANSITIONS, Order
from app.schemas.common import ok
from app.services import alerts
from app.services import fulfilment_service as ffs
from app.services.capacity import line_total
from app.services.common import assert_transition
from app.services.resource import Body, Edit, Qty0, Reason, Resource, add_labels, jsonable, next_doc_no, serialize

router = APIRouter()
Ref = Field(default=None, min_length=3, max_length=255)


def order_ids(a: Act):
    return select(Order.id).where(order_scope(a))


def inspection_ids(a: Act):
    return select(Inspection.id).where(Inspection.order_id.in_(order_ids(a)))


# ================================================================ inspections
async def inspection_view(a: Act, rows: Sequence[Inspection]) -> list[dict[str, Any]]:
    ids = [r.id for r in rows]
    seen: dict[uuid.UUID, set[str]] = {i: set() for i in ids}
    result: dict[uuid.UUID, Decision] = {}
    if ids:
        for i, c in (await a.db.execute(select(Finding.inspection_id, Finding.criterion).where(Finding.inspection_id.in_(ids), Finding.state == "CURRENT"))).all():
            seen[i].add(c)
        result = {d.inspection_id: d for d in (await a.db.execute(select(Decision).where(Decision.inspection_id.in_(ids), Decision.state != "SUPERSEDED"))).scalars().all()}
    out = []
    for r in rows:
        d = {**serialize(r), "missing": [c["name"] for c in r.criteria if c["name"] not in seen[r.id]], "is_mine": r.inspector_id == a.cu.id}
        if (x := result.get(r.id)) is not None:
            d.update(decision_id=str(x.id), decision_state=x.state, accepted=jsonable(x.accepted), rejected=jsonable(x.rejected), pending=jsonable(x.pending))
        out.append(d)
    return await add_labels(a.db, out)


inspections = Resource(router, "/inspections", Inspection, "grading", ("API-QLT-001", "API-QLT-002", "API-QLT-005"), lambda a: None if a.is_staff else Inspection.order_id.in_(order_ids(a)),
                       inspection_view, search=(Inspection.doc_no, Inspection.scheme_rev), filters=("status", "order_id", "lot_id"), sort=("inspected_at", "doc_no"))


class InspectionOpen(Body):
    order_id: uuid.UUID
    lot_id: uuid.UUID


class InspectionSubmit(Body):
    evidence_ref: Optional[str] = Ref
    note: Optional[str] = Field(default=None, max_length=500)


def _inspector(a: Act, i: Inspection) -> None:
    if i.inspector_id != a.cu.id:
        raise mandate_invalid("Only the named inspector may record this", "មានតែអ្នកត្រួតពិនិត្យដែលមានឈ្មោះប៉ុណ្ណោះអាចកត់ត្រាបាន")


@router.post("/inspections/open", tags=["inspections"])
async def open_inspection(body: InspectionOpen, a: Act = allow("grading", "manage")):
    """API-QLT-004 / FR-088: the person who opens it is the named inspector. The agreed standard is frozen here."""
    o = await orders.lock(a, body.order_id)
    if a.cu.role_code != "QUALITY_INSPECTOR":
        a.party(o.buyer_id, message="The buyer or a quality inspector opens the inspection")
    lot = await a.find(Lot, body.lot_id)
    presented = await ffs.arrived_quantity(a.db, o.id, lot.id)
    if presented <= 0:
        raise conflict("ARRIVAL_REQUIRED", "No delivered weight of this lot is waiting for inspection", "មិនមានទម្ងន់ឡូតិ៍នេះដែលបានមកដល់រង់ចាំការត្រួតពិនិត្យទេ")
    rev, criteria = await ffs.agreed_standard(a.db, o, lot)
    n = (await a.db.execute(select(func.count(Inspection.id)).where(Inspection.order_id == o.id, Inspection.lot_id == lot.id))).scalar() or 0
    i = Inspection(doc_no=await next_doc_no(a.db, "INS"), status="OPEN", lot_id=lot.id, order_id=o.id, attempt=n + 1, inspector_id=a.cu.id, scheme_rev=rev, criteria=criteria, presented=presented, inspected_at=clock.now(), created_by=a.cu.id)
    a.db.add(i)
    await a.db.flush()
    await alerts.queue(a.db, await alerts.members(a.db, o.seller_id), kind="INSPECTION", title=f"{i.doc_no}: inspection of {lot.lot_code} started", message=f"{jsonable(presented)} kg presented", href=f"/qlt/inspections?open={i.id}", entity=i)
    return await inspections.done(a, i, "OPEN", presented=presented, scheme_rev=rev)


@router.post("/inspections/{id}/submit", tags=["inspections"])
async def submit_inspection(id: uuid.UUID, body: InspectionSubmit, a: Act = allow("grading", "manage")):
    """API-QLT-003 / FR-089: every agreed criterion needs a finding before sign-off."""
    i = await inspections.lock(a, id)
    _inspector(a, i)
    assert_transition(INSPECTION_TRANSITIONS, i.status, "SUBMITTED", "Inspection")
    missing = (await inspections.one(a, i))["missing"]
    if missing:
        raise conflict("FINDING_REQUIRED", f"Record a finding for: {', '.join(missing)}", f"សូមកត់ត្រាលទ្ធផលសម្រាប់៖ {', '.join(missing)}", {"missing": missing})
    i.status, i.submitted_at, i.evidence_ref = "SUBMITTED", clock.now(), body.evidence_ref or i.evidence_ref
    return await inspections.done(a, i, "SUBMIT", reason=body.note)


# ================================================================ findings
async def finding_view(a: Act, rows: Sequence[Finding]) -> list[dict[str, Any]]:
    info = {i.id: i for i in (await a.db.execute(select(Inspection).where(Inspection.id.in_([x.inspection_id for x in rows])))).scalars().all()} if rows else {}
    return await add_labels(a.db, [{**serialize(x), "limit": next((c["limit"] for c in info[x.inspection_id].criteria if c["name"] == x.criterion), None), "is_mine": info[x.inspection_id].inspector_id == a.cu.id} for x in rows])


findings = Resource(router, "/findings", Finding, "grading", ("API-QLT-006", "API-QLT-007", "API-QLT-010"), lambda a: None if a.is_staff else Finding.inspection_id.in_(inspection_ids(a)), finding_view,
                    search=(Finding.criterion, Finding.observed), filters=("inspection_id", "outcome", "state"), sort=("criterion",))


class Observation(Body):
    observed: str = Field(min_length=1, max_length=255)
    unit: Optional[str] = Field(default=None, max_length=20)
    photo_ref: Optional[str] = Ref
    outcome: str = Field(pattern="^(PASS|FAIL)$")


class FindingNew(Observation):
    inspection_id: uuid.UUID
    criterion: str = Field(min_length=2, max_length=60)


class FindingCorrect(Observation):
    reason: Reason


def _evidence(x: Observation) -> None:
    if x.outcome == "FAIL" and not x.photo_ref:
        raise invalid("EVIDENCE_REQUIRED", "A failed criterion needs a photo", "លក្ខណៈវិនិច្ឆ័យដែលមិនឆ្លងកាត់ត្រូវការរូបថត")


@router.post("/findings/record", tags=["findings"])
async def record_finding(body: FindingNew, a: Act = allow("grading", "manage")):
    """API-QLT-009 / FR-090: refers to one criterion of the agreed standard."""
    i = await inspections.lock(a, body.inspection_id)
    _inspector(a, i)
    if i.status != "OPEN":
        raise conflict("INVALID_STATE", "The inspection is signed. Correct a finding instead.", "ការត្រួតពិនិត្យបានចុះហត្ថលេខាហើយ។ សូមកែលទ្ធផលជំនួសវិញ។")
    names = {c["name"].lower(): c["name"] for c in i.criteria}
    if body.criterion.lower() not in names:
        raise invalid("UNKNOWN_CRITERION", f"The agreement lists: {', '.join(names.values())}", f"កិច្ចសន្យាមាន៖ {', '.join(names.values())}", {"criteria": list(names.values())})
    _evidence(body)
    name = names[body.criterion.lower()]
    if (await a.db.execute(select(Finding.id).where(Finding.inspection_id == i.id, Finding.criterion == name, Finding.state == "CURRENT"))).first():
        raise conflict("DUPLICATE_FINDING", "This criterion already has a finding. Correct it instead.", "លក្ខណៈវិនិច្ឆ័យនេះមានលទ្ធផលរួចហើយ")
    x = Finding(**{**body.model_dump(), "criterion": name}, created_by=a.cu.id)
    a.db.add(x)
    return await findings.done(a, x, "RECORD", outcome=x.outcome)


@router.post("/findings/{id}/correct", tags=["findings"])
async def correct_finding(id: uuid.UUID, body: FindingCorrect, a: Act = allow("grading", "manage")):
    """API-QLT-008 / FR-091: both versions stay readable."""
    x = await findings.visible(a, id)
    i = await inspections.lock(a, x.inspection_id)
    _inspector(a, i)
    x = await findings.lock(a, id)
    if i.status == "FINALIZED" or x.state != "CURRENT":
        raise conflict("INVALID_STATE", "Only the current finding of an open decision can be corrected", "អាចកែបានតែលទ្ធផលបច្ចុប្បន្ន")
    _evidence(body)
    x.state = "SUPERSEDED"
    new = Finding(inspection_id=i.id, criterion=x.criterion, supersedes_id=x.id, created_by=a.cu.id, **body.model_dump())
    a.db.add(new)
    return await findings.done(a, new, "CORRECT", reason=body.reason, outcome=new.outcome, prior=x.observed)


# ================================================================ decisions
async def decision_view(a: Act, rows: Sequence[Decision]) -> list[dict[str, Any]]:
    info = {i.id: (i, o) for i, o in (await a.db.execute(select(Inspection, Order).join(Order, Order.id == Inspection.order_id).where(Inspection.id.in_([x.inspection_id for x in rows])))).all()} if rows else {}
    out = []
    for x in rows:
        i, o = info[x.inspection_id]
        out.append({**serialize(x), "order_id": str(o.id), "lot_id": str(i.lot_id), "presented": jsonable(i.presented), "payable": jsonable(line_total(x.accepted, await ffs.unit_price(a.db, o, i.lot_id), o.currency)),
                    "currency": o.currency, "is_mine": x.submitted_by == a.cu.id or i.inspector_id == a.cu.id})
    return await add_labels(a.db, out)


decisions = Resource(router, "/decisions", Decision, "grading", ("API-QLT-011", "API-QLT-013", "API-QLT-017"), lambda a: None if a.is_staff else Decision.inspection_id.in_(inspection_ids(a)), decision_view,
                     search=(Decision.reason,), filters=("inspection_id", "state"), sort=("decided_at",), default_sort="-decided_at")


class DecisionNew(Body):
    inspection_id: uuid.UUID
    accepted: Qty0
    rejected: Qty0 = ZERO
    pending: Qty0 = ZERO
    reason: Reason
    disposition: Optional[str] = Field(default=None, pattern="^(RETURN|DISPOSE)$")
    disposition_ref: Optional[str] = Ref


class DecisionEdit(Edit):
    accepted: Optional[Qty0] = None
    rejected: Optional[Qty0] = None
    pending: Optional[Qty0] = None
    reason: Optional[Reason] = None
    disposition: Optional[str] = Field(default=None, pattern="^(RETURN|DISPOSE)$")
    disposition_ref: Optional[str] = Ref


def _balance(i: Inspection, d: Decision) -> None:
    """FR-092"""
    total = d.accepted + d.rejected + d.pending
    if total != i.presented:
        raise invalid("MASS_IMBALANCE", f"Accepted, rejected and pending total {jsonable(total)} kg, but {jsonable(i.presented)} kg was presented", f"សរុប {jsonable(total)} គ.ក្រ មិនស្មើនឹង {jsonable(i.presented)} គ.ក្រ ដែលបានបង្ហាញ",
                      {"total": jsonable(total), "presented": jsonable(i.presented)})


@router.post("/decisions", status_code=201, tags=["decisions"])
async def create_decision(body: DecisionNew, a: Act = allow("grading", "create")):
    """API-QLT-012"""
    i = await inspections.lock(a, body.inspection_id)
    _inspector(a, i)
    if i.status != "SUBMITTED":
        raise conflict("INVALID_STATE", "Sign the inspection first", "សូមចុះហត្ថលេខាលើការត្រួតពិនិត្យជាមុន", {"current": i.status})
    if (await a.db.execute(select(Decision.id).where(Decision.inspection_id == i.id))).first():
        raise conflict("DUPLICATE_DECISION", "This inspection already has a decision", "ការត្រួតពិនិត្យនេះមានសេចក្តីសម្រេចរួចហើយ")
    d = Decision(**body.model_dump(), decided_at=clock.now(), created_by=a.cu.id)
    _balance(i, d)
    a.db.add(d)
    return await decisions.done(a, d, "CREATE", accepted=d.accepted, rejected=d.rejected, pending=d.pending)


async def _decision(a: Act, id: uuid.UUID) -> tuple[Decision, Inspection]:
    d = await decisions.visible(a, id)
    i = await inspections.lock(a, d.inspection_id)
    return await decisions.lock(a, id), i


@router.patch("/decisions/{id}", tags=["decisions"])
async def edit_decision(id: uuid.UUID, body: DecisionEdit, a: Act = allow("grading", "update")):
    """API-QLT-014"""
    d, i = await _decision(a, id)
    _inspector(a, i)
    if d.state != "DRAFT":
        raise conflict("INVALID_STATE", "Only a draft can be edited", "អាចកែបានតែសេចក្តីព្រាង")
    check_version(d, body.row_version)
    for k, v in body.model_dump(exclude_unset=True, exclude={"row_version"}).items():
        if v is not None or k.startswith("disposition"):
            setattr(d, k, v)
    _balance(i, d)
    return await decisions.done(a, d, "UPDATE", accepted=d.accepted, rejected=d.rejected, pending=d.pending)


@router.post("/decisions/{id}/submit", tags=["decisions"])
async def submit_decision(id: uuid.UUID, body: Empty, a: Act = allow("grading", "manage")):
    """API-QLT-015 / FR-092"""
    d, i = await _decision(a, id)
    _inspector(a, i)
    if d.state != "DRAFT":
        raise conflict("INVALID_STATE", "This decision is already submitted", "សេចក្តីសម្រេចនេះបានដាក់ស្នើរួចហើយ")
    _balance(i, d)
    if d.rejected > 0 and not (d.disposition and d.disposition_ref):
        raise invalid("DISPOSITION_REQUIRED", "State where the rejected weight goes, with its record", "សូមបញ្ជាក់ទីដៅនៃទម្ងន់ដែលបដិសេធ ព្រមទាំងឯកសារយោង")
    d.state, d.submitted_by, d.decided_at = "SUBMITTED", a.cu.id, clock.now()
    o = await a.find(Order, i.order_id)
    await alerts.queue(a.db, await alerts.members(a.db, o.buyer_id, o.seller_id), kind="DECISION", title=f"{i.doc_no}: {jsonable(d.accepted)} kg accepted, {jsonable(d.rejected)} rejected, {jsonable(d.pending)} pending", message=d.reason, href=f"/qlt/decisions?open={d.id}", entity=d)
    return await decisions.done(a, d, "SUBMIT", accepted=d.accepted, rejected=d.rejected, pending=d.pending)


@router.post("/decisions/{id}/finalize", tags=["decisions"])
async def finalize_decision(id: uuid.UUID, body: Empty, a: Act = allow("grading", "manage")):
    """API-QLT-016 / FR-093: a second person confirms. Only the accepted weight becomes payable."""
    d, i = await _decision(a, id)
    o = await a.find(Order, i.order_id)
    if a.cu.role_code not in ("QUALITY_INSPECTOR", "MARKETPLACE_MODERATOR"):
        a.party(o.buyer_id, message="The buyer, an inspector or a moderator finalizes the decision")
    if d.state != "SUBMITTED":
        raise conflict("INVALID_STATE", "Submit the decision first", "សូមដាក់ស្នើសេចក្តីសម្រេចជាមុន", {"current": d.state})
    if d.submitted_by == a.cu.id:
        raise forbidden("A different person must finalize the decision (segregation of duties)")
    _balance(i, d)
    assert_transition(INSPECTION_TRANSITIONS, i.status, "FINALIZED", "Inspection")
    d.state, d.decided_at, i.status = "FINAL", clock.now(), "FINALIZED"
    await ffs.post_outcome(a, i, d, d.accepted, d.rejected, d.disposition, d.disposition_ref)
    await a.audit("FINALIZE", i)
    return await decisions.done(a, d, "FINALIZE", accepted=d.accepted, rejected=d.rejected, pending=d.pending)


# ================================================================ disputes
async def dispute_view(a: Act, rows: Sequence[Dispute]) -> list[dict[str, Any]]:
    return await add_labels(a.db, [{**serialize(x), "is_owner": x.owner_id == a.cu.id} for x in rows])


disputes = Resource(router, "/disputes", Dispute, "grading", ("API-QLT-018", "API-QLT-019", "API-QLT-022"), lambda a: None if a.is_staff else Dispute.order_id.in_(order_ids(a)), dispute_view,
                    search=(Dispute.doc_no, Dispute.resolution_ref), filters=("status", "order_id", "owner_id"), sort=("hold_amount", "doc_no"))


class DisputeOpen(Body):
    decision_id: uuid.UUID
    statement: str = Field(min_length=3, max_length=1000)
    evidence_ref: Optional[str] = Ref


class DisputeResolve(Body):
    action: str = Field(default="RESOLVE", pattern="^(REVIEW|RESOLVE)$")
    accepted: Qty0 = ZERO
    remedy: Optional[str] = Field(default=None, pattern="^(RETURN|DISPOSE)$")
    resolution: Optional[str] = Field(default=None, min_length=3, max_length=1000)
    resolution_ref: Optional[str] = Ref


@router.post("/disputes/open", tags=["disputes"])
async def open_dispute(body: DisputeOpen, a: Act = allow("grading", "manage")):
    """API-QLT-021 / FR-094: the pending weight and its value stay on hold with a named independent reviewer."""
    d, i = await _decision(a, body.decision_id)
    o = await a.lock(Order, i.order_id)
    if not a.is_staff:
        a.party(o.buyer_id, o.seller_id)
    if d.state != "FINAL" or d.pending <= 0:
        raise conflict("NOTHING_PENDING", "Only a final decision with pending weight can be disputed", "មានតែសេចក្តីសម្រេចចុងក្រោយដែលមានទម្ងន់រង់ចាំប៉ុណ្ណោះអាចតវ៉ាបាន")
    if (await a.db.execute(select(Dispute.id).where(Dispute.decision_id == d.id, Dispute.status != "RESOLVED"))).first():
        raise conflict("DUPLICATE_DISPUTE", "This decision is already under review", "សេចក្តីសម្រេចនេះកំពុងត្រូវបានពិនិត្យ")
    x = Dispute(doc_no=await next_doc_no(a.db, "DSP"), status="OPEN", decision_id=d.id, order_id=o.id, opened_by=a.cu.id, evidence={"statement": body.statement, "ref": body.evidence_ref}, owner_id=await ffs.case_owner(a.db, [o.buyer_id, o.seller_id], {a.cu.id}),
                quantity=d.pending, hold_amount=line_total(d.pending, await ffs.unit_price(a.db, o, i.lot_id), o.currency), currency=o.currency, created_by=a.cu.id)
    a.db.add(x)
    await a.db.flush()
    if o.status == "DELIVERED":
        assert_transition(ORDER_TRANSITIONS, o.status, "DISPUTED", "Order")
        o.status = "DISPUTED"
        await a.audit("DISPUTE", o)
    await alerts.queue(a.db, [x.owner_id, *await alerts.members(a.db, o.buyer_id, o.seller_id)], kind="DISPUTE", title=f"{x.doc_no}: {jsonable(x.quantity)} kg and {jsonable(x.hold_amount)} {x.currency} under review", message=body.statement, href=f"/qlt/disputes?open={x.id}", entity=x)
    return await disputes.done(a, x, "OPEN", quantity=x.quantity, hold_amount=x.hold_amount)


@router.post("/disputes/{id}/resolve", tags=["disputes"])
async def resolve_dispute(id: uuid.UUID, body: DisputeResolve, a: Act = allow("grading", "manage")):
    """API-QLT-020 / FR-095: the assigned reviewer documents the result; the decision gets a new revision."""
    x = await disputes.visible(a, id)
    d, i = await _decision(a, x.decision_id)
    x = await disputes.lock(a, id)
    o = await a.find(Order, x.order_id)
    if x.owner_id != a.cu.id:
        raise mandate_invalid("Only the assigned independent reviewer may resolve this dispute", "មានតែអ្នកពិនិត្យឯករាជ្យដែលបានចាត់តាំងប៉ុណ្ណោះអាចដោះស្រាយបាន")
    if body.action == "REVIEW" or x.status == "OPEN":
        assert_transition(DISPUTE_TRANSITIONS, x.status, "REVIEWING", "Dispute")
        x.status = "REVIEWING"
        if body.action == "REVIEW":
            return await disputes.done(a, x, "REVIEW", reason=body.resolution)
        await a.audit("REVIEW", x)
    assert_transition(DISPUTE_TRANSITIONS, x.status, "RESOLVED", "Dispute")
    if not body.resolution or not body.resolution_ref:
        raise invalid("RESOLUTION_REQUIRED", "Document the resolution and its record reference", "សូមកត់ត្រាដំណោះស្រាយ និងឯកសារយោង")
    if body.accepted > x.quantity:
        raise invalid("MASS_IMBALANCE", f"Only {jsonable(x.quantity)} kg is disputed", f"មានតែ {jsonable(x.quantity)} គ.ក្រ ដែលមានវិវាទ")
    rejected = x.quantity - body.accepted
    if rejected > 0 and body.remedy is None:
        raise invalid("DISPOSITION_REQUIRED", "State whether the refused weight is returned or disposed of", "សូមបញ្ជាក់ថាទម្ងន់ដែលបដិសេធត្រូវត្រឡប់វិញ ឬបំផ្លាញ")
    new = Decision(inspection_id=i.id, accepted=d.accepted + body.accepted, rejected=d.rejected + rejected, pending=ZERO, reason=f"{x.doc_no}: {body.resolution}", decided_at=clock.now(), revision=d.revision + 1, state="FINAL", submitted_by=a.cu.id,
                   disposition=body.remedy if rejected > 0 else d.disposition, disposition_ref=body.resolution_ref if rejected > 0 else d.disposition_ref, created_by=a.cu.id)
    _balance(i, new)
    d.state = "SUPERSEDED"
    a.db.add(new)
    await a.db.flush()
    await ffs.post_outcome(a, i, new, body.accepted, rejected, body.remedy, body.resolution_ref)
    await a.audit("FINALIZE", new, reason=body.resolution, accepted=new.accepted, rejected=new.rejected)
    x.status, x.remedy, x.resolution, x.resolution_ref = "RESOLVED", body.remedy if rejected > 0 else "ACCEPT", body.resolution, body.resolution_ref
    await alerts.queue(a.db, await alerts.members(a.db, o.buyer_id, o.seller_id), kind="DISPUTE", title=f"{x.doc_no} resolved: {jsonable(body.accepted)} kg accepted, {jsonable(rejected)} kg refused", message=body.resolution, href=f"/qlt/disputes?open={x.id}", entity=x)
    return await disputes.done(a, x, "RESOLVE", reason=body.resolution, extra={"decision_id": str(new.id)})


@router.get("/workspace/to-inspect", tags=["workspace"])
async def to_inspect(a: Act = allow("grading", "view")):
    """Delivered lots that still wait for an inspection."""
    from app.models.fulfilment import Cargo, Shipment

    stmt = (select(Shipment.order_id, Cargo.lot_id, func.max(Shipment.delivered_at)).join(Cargo, Cargo.shipment_id == Shipment.id).join(Order, Order.id == Shipment.order_id)
            .where(Shipment.status == "DELIVERED", Cargo.removed_at.is_(None), or_(Order.status.in_(("ALLOCATED", "DELIVERED", "DISPUTED", "CONFIRMED")))).group_by(Shipment.order_id, Cargo.lot_id).order_by(func.max(Shipment.delivered_at).desc()).limit(200))
    if not a.is_staff:
        stmt = stmt.where(Shipment.order_id.in_(order_ids(a)))
    out = []
    for order_id, lot_id, at in (await a.db.execute(stmt)).all():
        left = await ffs.arrived_quantity(a.db, order_id, lot_id)
        if left > 0:
            out.append({"id": f"{order_id}:{lot_id}", "order_id": str(order_id), "lot_id": str(lot_id), "quantity": jsonable(left), "delivered_at": jsonable(at)})
    return ok(await add_labels(a.db, out))


__all__ = ["router"]
