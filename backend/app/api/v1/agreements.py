"""M09 Farm purchase agreements: agreements, acceptances, amendments, schedules."""
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional, Sequence
import uuid

from fastapi import APIRouter, Response
from pydantic import Field
from sqlalchemy import select

from app.api.v1.farming import Empty
from app.api.v1.orders import order_scope, orders
from app.core import clock
from app.core.act import Act, allow, check_version, invalid
from app.core.config import get_settings
from app.core.exceptions import conflict
from app.models.contract import AGREEMENT_TRANSITIONS, AMENDMENT_TRANSITIONS, Acceptance, Agreement, Amendment, Schedule
from app.models.kf_base import ZERO
from app.models.trade import Order, Reservation
from app.schemas.common import ok
from app.services import agreement_service as ags
from app.services import capacity, finance_service, order_service
from app.services.fx import current_rate, quote_of
from app.services.common import assert_transition, get_system_settings
from app.services.export_service import render_document_pdf
from app.services.resource import Body, Edit, Money, Qty, Rate01, Reason, Resource, add_labels, jsonable, next_doc_no, patch, serialize, utc

router = APIRouter()


def agreement_ids(a: Act):
    return select(Agreement.id).where(Agreement.order_id.in_(select(Order.id).where(order_scope(a))))


# ================================================================ agreements
async def agreement_view(a: Act, rows: Sequence[Agreement]) -> list[dict[str, Any]]:
    by_order = {o.id: o for o in (await a.db.execute(select(Order).where(Order.id.in_([r.order_id for r in rows])))).scalars().all()} if rows else {}
    out = []
    for g in rows:
        o = by_order[g.order_id]
        signed = await ags.signatures(a.db, g)
        out.append({**serialize(g), "buyer_id": str(o.buyer_id), "seller_id": str(o.seller_id), "quantity": jsonable(ags.quantity_of(g.terms)), "deposit_received": jsonable(o.advance_received),
                    "seller_accepted": o.seller_id in signed, "buyer_accepted": o.buyer_id in signed, "accepted_by_me": a.org_id in signed,
                    "my_side": "BUYER" if o.buyer_id == a.org_id else "SELLER" if o.seller_id == a.org_id else None,
                    "cancel_requested_by_me": g.cancel_requested_by is not None and g.cancel_requested_by == a.org_id})
    return await add_labels(a.db, out)


agreements = Resource(router, "/agreements", Agreement, "agreements", ("API-AGR-001", "API-AGR-003", "API-AGR-008"),
                      lambda a: None if a.is_staff else Agreement.id.in_(agreement_ids(a)), agreement_view,
                      search=(Agreement.doc_no, Agreement.digest), filters=("status", "order_id", "currency"), sort=("effective_at", "expected_value", "doc_no"))


class Criterion(Body):
    name: str = Field(min_length=2, max_length=60)
    limit: str = Field(min_length=1, max_length=200)


class Clauses(Body):
    tolerance_pct: Optional[Decimal] = Field(default=None, ge=0, le=20)
    location: Optional[str] = Field(default=None, min_length=2, max_length=200)
    criteria: Optional[list[Criterion]] = Field(default=None, min_length=1, max_length=15)
    inspection_method: Optional[str] = Field(default=None, min_length=3, max_length=500)
    shortfall_remedy: Optional[str] = Field(default=None, min_length=3, max_length=1000)
    cancellation: Optional[str] = Field(default=None, min_length=3, max_length=1000)
    notes: Optional[str] = Field(default=None, max_length=1000)

    def given(self) -> dict[str, Any]:
        d = jsonable(self.model_dump(exclude_none=True, include=set(ags.CLAUSES)))
        names = [x["name"].lower() for x in d.get("criteria", [])]
        if len(names) != len(set(names)):
            raise invalid("DUPLICATE_CRITERION", "Each criterion may appear once", "លក្ខណៈវិនិច្ឆ័យនីមួយៗអាចមានតែម្តង")
        return d


class AgreementNew(Clauses):
    order_id: uuid.UUID
    deposit_rate: Optional[Rate01] = None


class AgreementEdit(Clauses, Edit):
    deposit_rate: Optional[Rate01] = None


class CancelAgreement(Body):
    reason: Reason
    evidence_ref: Optional[str] = Field(default=None, min_length=3, max_length=255)
    refund: Optional[Decimal] = Field(default=None, ge=0, max_digits=18, decimal_places=4)


@router.post("/agreements", status_code=201, tags=["agreements"])
async def create_agreement(body: AgreementNew, a: Act = allow("agreements", "create")):
    """API-AGR-002: one live agreement per order, prefilled from the order's frozen specification."""
    a.trader()
    o = await orders.lock(a, body.order_id)
    a.party(o.buyer_id, o.seller_id)
    if o.status not in ("PLACED", "CONFIRMED"):
        raise conflict("INVALID_STATE", "This order can no longer receive an agreement", "ការបញ្ជាទិញនេះមិនអាចបង្កើតកិច្ចសន្យាបានទៀតទេ")
    if await ags.live_agreement(a.db, o.id):
        raise conflict("DUPLICATE_AGREEMENT", "This order already has an agreement", "ការបញ្ជាទិញនេះមានកិច្ចសន្យារួចហើយ")
    lines = await ags.current_lines(a.db, o.id)
    specs = list(dict.fromkeys(f"{x.grade}: {x.snapshot.get('grade_label') or '-'}" for x in lines))
    clauses = {
        "tolerance_pct": "0", "location": lines[0].snapshot.get("public_area") or lines[0].snapshot["farm"], "criteria": [{"name": "Grade", "limit": "; ".join(specs)}],
        "inspection_method": "Net weight and every listed criterion are checked at arrival by the named inspector.",
        "shortfall_remedy": "A shortfall is proposed as an amendment. The original quantity binds until both parties accept the change.",
        "cancellation": "Both parties confirm a cancellation. The unused deposit is refunded unless they agree otherwise.", **body.given(),
        "exchange_rate": quote_of(await current_rate(a.db)),
    }
    g = Agreement(doc_no=await next_doc_no(a.db, "AGR"), status="DRAFT", order_id=o.id, deposit_rate=body.deposit_rate if body.deposit_rate is not None else Decimal(str(get_settings().DEPOSIT_RATE)),
                  currency=o.currency, created_by=a.cu.id)
    await ags.refresh(a.db, g, o, clauses)
    a.db.add(g)
    return await agreements.done(a, g, "CREATE", digest=g.digest)


async def _locked(a: Act, id: uuid.UUID) -> tuple[Agreement, Order]:
    g = await agreements.visible(a, id)
    o = await a.lock(Order, g.order_id)
    return await agreements.lock(a, id), o


async def _with_pool(a: Act, id: uuid.UUID) -> tuple[Agreement, Order, Any]:
    """Lock order: pools, order, agreement. The same order is used by every capacity command."""
    g = await agreements.visible(a, id)
    pools = await capacity.lock_pools(a.db, [(await a.find(Reservation, ln.reservation_id)).pool_id for ln in await ags.current_lines(a.db, g.order_id)])
    g, o = await _locked(a, id)
    return g, o, pools


@router.patch("/agreements/{id}", tags=["agreements"])
async def edit_agreement(id: uuid.UUID, body: AgreementEdit, a: Act = allow("agreements", "update")):
    """API-AGR-004: before signing only. A change after submission is a new revision that needs new signatures."""
    g, o = await _locked(a, id)
    a.party(o.buyer_id, o.seller_id)
    if g.status not in ("DRAFT", "SUBMITTED"):
        raise conflict("INVALID_STATE", "Signed terms change only through an amendment", "លក្ខខណ្ឌដែលបានចុះហត្ថលេខាអាចកែបានតែតាមរយៈវិសោធនកម្ម")
    check_version(g, body.row_version)
    if body.deposit_rate is not None:
        g.deposit_rate = body.deposit_rate
    old = g.digest
    await ags.refresh(a.db, g, o, {**ags.clauses_of(g.terms), **body.given(), "exchange_rate": quote_of(await current_rate(a.db))})
    if g.status == "SUBMITTED" and g.digest != old:
        g.revision += 1
        await ags.notify(a, g, o, f"terms changed to revision {g.revision}", "Read and accept the new version.")
    return await agreements.done(a, g, "UPDATE", digest=g.digest, revision=g.revision)


@router.post("/agreements/{id}/submit", tags=["agreements"])
async def submit_agreement(id: uuid.UUID, body: Empty, a: Act = allow("agreements", "manage")):
    """API-AGR-005 / FR-070: freezes the terms for review."""
    g, o = await _locked(a, id)
    party = a.party(o.buyer_id, o.seller_id)
    assert_transition(AGREEMENT_TRANSITIONS, g.status, "SUBMITTED", "Agreement")
    await ags.refresh(a.db, g, o, ags.clauses_of(g.terms))
    g.status = "SUBMITTED"
    await a.db.flush()
    await ags.notify(a, g, o, "ready for your signature", f"Value {jsonable(g.expected_value)} {g.currency}, deposit {jsonable(g.deposit_amount)} {g.currency}", o.seller_id if party == o.buyer_id else o.buyer_id)
    return await agreements.done(a, g, "SUBMIT", digest=g.digest)


@router.post("/agreements/{id}/activate", tags=["agreements"])
async def activate_agreement(id: uuid.UUID, body: Empty, a: Act = allow("agreements", "manage")):
    """API-AGR-006 / FR-071. A verified deposit activates a signed agreement by itself."""
    g, o = await _locked(a, id)
    a.party(o.buyer_id, o.seller_id)
    await ags.activate(a, g, o)
    await a.db.commit()
    return ok(await agreements.one(a, g))


@router.post("/agreements/{id}/cancel", tags=["agreements"])
async def cancel_agreement(id: uuid.UUID, body: CancelAgreement, a: Act = allow("agreements", "manage")):
    """API-AGR-007 / FR-073 / WF-17: the first party requests, the other confirms. Nothing changes before both agree."""
    g, o, _ = await _with_pool(a, id)
    mine = a.party(o.buyer_id, o.seller_id)
    assert_transition(AGREEMENT_TRANSITIONS, g.status, "CANCELLED", "Agreement")
    free = await finance_service.unused_advance(a.db, o)
    if body.refund is not None and body.refund > free:
        raise invalid("REFUND_EXCEEDS", f"The unused deposit is {jsonable(free)}", f"ប្រាក់កក់ដែលនៅសល់គឺ {jsonable(free)}", {"available": jsonable(free)})
    if g.cancel_requested_by is None or g.cancel_requested_by == mine:
        g.cancel_requested_by, g.cancel_reason, g.cancel_evidence_ref = mine, body.reason, body.evidence_ref
        g.cancel_refund = body.refund if body.refund is not None else free
        await ags.notify(a, g, o, "cancellation requested", f"{body.reason}. Refund {jsonable(g.cancel_refund)} {g.currency}.", o.seller_id if mine == o.buyer_id else o.buyer_id)
        return await agreements.done(a, g, "REQUEST_CANCEL", reason=body.reason, refund=g.cancel_refund)
    if body.refund is not None and body.refund != g.cancel_refund:
        raise conflict("TERMS_DIFFER", f"The request names a refund of {jsonable(g.cancel_refund)}. Confirm the same amount.", "ចំនួនប្រាក់សំណងមិនដូចគ្នា", {"refund": jsonable(g.cancel_refund)})
    await order_service.cancel_order(a, o.id, g.cancel_reason or body.reason, g.cancel_evidence_ref or f"agreement:{g.doc_no}", agreed=True)
    g.status = "CANCELLED"
    await a.db.flush()
    refunds = await finance_service.request_refunds(a, o, g.cancel_refund or ZERO, f"Agreement {g.doc_no} cancelled: {g.cancel_reason}")
    return await agreements.done(a, g, "CANCEL", reason=body.reason, extra={"refunds": [r.doc_no for r in refunds]})


@router.get("/agreements/{id}/document", tags=["agreements"])
async def agreement_document(id: uuid.UUID, a: Act = allow("agreements", "view")):
    """Appendix K purchase agreement (PDF)."""
    g = await agreements.visible(a, id)
    t, s = g.terms, await get_system_settings(a.db)
    signed = (await a.db.execute(select(Acceptance).where(Acceptance.agreement_id == g.id, Acceptance.digest == g.digest, Acceptance.withdrawn_at.is_(None)).order_by(Acceptance.accepted_at))).scalars().all()
    who = await add_labels(a.db, [serialize(x) for x in signed])
    when = {str(x.id): x.accepted_at.astimezone(clock.LOCAL_TZ).strftime("%d %b %Y %H:%M") for x in signed}
    pdf = render_document_pdf(
        title="FARM PURCHASE AGREEMENT", subtitle=f"{g.doc_no} · revision {g.revision} · {g.status}", org_name=s.org_name_en, org_info=s.address,
        meta_lines=[("Seller", f"{t['seller']['name_en']} / {t['seller']['name_km']}"), ("Buyer", f"{t['buyer']['name_en']} / {t['buyer']['name_km']}"), ("Order", t["order"]), ("Delivery place", t["location"]),
                    ("Weight tolerance", f"{t['tolerance_pct']} %"), *[(f"Criterion: {c['name']}", c["limit"]) for c in t["criteria"]], *([("Exchange rate", f"1 USD = {fx['rate']} KHR, {fx['source']}")] if (fx := t.get("exchange_rate")) else []), ("Inspection", t["inspection_method"]), ("Shortfall", t["shortfall_remedy"]),
                    ("Cancellation", t["cancellation"]), *[(f"Accepted: {x.get('party_label', '')}", f"{x.get('actor_label', '')}, {when[x['id']]}, {x['method']}") for x in who]],
        headers=["Produce", "Grade", "Delivery window", "Quantity (kg)", f"Price ({g.currency}/kg)", f"Amount ({g.currency})"],
        rows=[[f"{x['crop_en']} {x['variety']} / {x['crop_km']}", x["grade"], f"{x['deliver_from']} to {x['deliver_to']}", x["quantity"], x["unit_price"], x["amount"]] for x in t["lines"]],
        totals=[(f"Expected value ({g.currency})", t["expected_value"]), (f"Deposit {jsonable(g.deposit_rate * 100)} %", t["deposit"])],
        footer_note=f"Document digest (SHA-256): {g.digest}",
    )
    return Response(bytes(pdf), media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{g.doc_no}.pdf"', "Cache-Control": "private, no-store"})


# ================================================================ acceptances
async def acceptance_view(a: Act, rows: Sequence[Acceptance]) -> list[dict[str, Any]]:
    current = {i: d for i, d in (await a.db.execute(select(Agreement.id, Agreement.digest).where(Agreement.id.in_([x.agreement_id for x in rows])))).all()} if rows else {}
    return await add_labels(a.db, [{**serialize(x), "state": "WITHDRAWN" if x.withdrawn_at else "CURRENT" if x.digest == current[x.agreement_id] else "OLDER_VERSION", "is_mine": x.party_id == a.org_id} for x in rows])


acceptances = Resource(router, "/acceptances", Acceptance, "agreements", ("API-AGR-009", "API-AGR-010", ""), lambda a: None if a.is_staff else Acceptance.agreement_id.in_(agreement_ids(a)),
                       acceptance_view, search=(Acceptance.digest, Acceptance.evidence_ref), filters=("agreement_id", "party_id", "digest"), sort=("accepted_at",), default_sort="-accepted_at")


class AcceptanceNew(Body):
    agreement_id: uuid.UUID
    digest: str = Field(pattern="^[0-9a-f]{64}$")
    method: str = Field(default="IN_APP", pattern="^(IN_APP|PAPER)$")
    language: str = Field(default="km", pattern="^(km|en)$")
    evidence_ref: Optional[str] = Field(default=None, min_length=3, max_length=255)
    signature_ref: Optional[str] = Field(default=None, max_length=255)


class WithReason(Body):
    reason: Reason


@router.post("/acceptances/record", tags=["acceptances"])
async def record_acceptance(body: AcceptanceNew, a: Act = allow("agreements", "manage")):
    """API-AGR-012 / FR-071 / FR-072"""
    g, o = await _locked(a, body.agreement_id)
    if body.method == "PAPER" and not body.evidence_ref:
        raise invalid("EVIDENCE_REQUIRED", "Attach the signed paper", "សូមភ្ជាប់ឯកសារដែលបានចុះហត្ថលេខា")
    x = await ags.accept(a, g, o, body.digest, method=body.method, language=body.language, evidence_ref=body.evidence_ref, signature_ref=body.signature_ref)
    await a.db.commit()
    return ok({**await acceptances.one(a, x), "agreement_status": g.status})


@router.post("/acceptances/{id}/withdraw", tags=["acceptances"])
async def withdraw_acceptance(id: uuid.UUID, body: WithReason, a: Act = allow("agreements", "manage")):
    """API-AGR-011 / FR-073: possible until the other party signs. Afterwards it opens a cancellation review."""
    x = await acceptances.visible(a, id)
    g, o = await _locked(a, x.agreement_id)
    x = await acceptances.lock(a, id)
    mine = a.party(x.party_id, message="Only the party that accepted may withdraw")
    if x.withdrawn_at:
        raise conflict("INVALID_STATE", "This acceptance is already withdrawn", "ការទទួលយកនេះបានដកវិញរួចហើយ")
    if g.status == "ACTIVE":
        if g.cancel_requested_by is None:
            g.cancel_requested_by, g.cancel_reason, g.cancel_refund = mine, body.reason, await finance_service.unused_advance(a.db, o)
            await a.audit("REQUEST_CANCEL", g, reason=body.reason)
            await ags.notify(a, g, o, "cancellation requested", body.reason, o.seller_id if mine == o.buyer_id else o.buyer_id)
        return await acceptances.done(a, x, "WITHDRAW_REFUSED", reason=body.reason, extra={"agreement_status": g.status, "cancellation_review": True})
    if g.status != "SUBMITTED":
        raise conflict("INVALID_STATE", f"The agreement is {g.status.lower()}", "កិច្ចសន្យាមិនស្ថិតក្នុងស្ថានភាពដែលអាចដកវិញបានទេ", {"current": g.status})
    x.withdrawn_at, x.withdraw_reason = clock.now(), body.reason
    return await acceptances.done(a, x, "WITHDRAW", reason=body.reason, extra={"agreement_status": g.status, "cancellation_review": False})


# ================================================================ amendments
async def amendment_view(a: Act, rows: Sequence[Amendment]) -> list[dict[str, Any]]:
    out = []
    for m in rows:
        out.append({**serialize(m), "my_turn": m.status == "SUBMITTED" and a.org_id is not None and m.proposed_by_org != a.org_id, "is_mine": m.proposed_by_org == a.org_id,
                    "value_change": m.effects.get("value_change"), "quantity_change": m.effects.get("quantity_change"), "currency": m.effects.get("currency")})
    return await add_labels(a.db, out)


amendments = Resource(router, "/amendments", Amendment, "agreements", ("API-AGR-013", "API-AGR-015", "API-AGR-020"), lambda a: None if a.is_staff else Amendment.agreement_id.in_(agreement_ids(a)),
                      amendment_view, search=(Amendment.doc_no, Amendment.reason), filters=("status", "agreement_id"), sort=("proposed_at", "doc_no"))


class NewTerms(Clauses):
    line: Optional[uuid.UUID] = None
    quantity: Optional[Qty] = None
    unit_price: Optional[Money] = None
    deliver_from: Optional[date] = None
    deliver_to: Optional[date] = None


class AmendmentNew(Body):
    agreement_id: uuid.UUID
    new_terms: NewTerms
    reason: Reason


class AmendmentEdit(Edit):
    new_terms: Optional[NewTerms] = None
    reason: Optional[Reason] = None


def _proposal(g: Agreement, t: NewTerms) -> tuple[dict[str, Any], dict[str, Any]]:
    t.given()
    new = jsonable(t.model_dump(exclude_none=True))
    if len(g.terms["lines"]) > 1 and t.line is None and any((t.quantity, t.unit_price, t.deliver_from, t.deliver_to)):
        raise invalid("LINE_REQUIRED", "Choose the line to change", "សូមជ្រើសរើសជួរដែលត្រូវកែប្រែ")
    if t.line and str(t.line) not in [x["line"] for x in g.terms["lines"]]:
        raise invalid("UNKNOWN_LINE", "The line is not part of this agreement", "ជួរនេះមិនមាននៅក្នុងកិច្ចសន្យាទេ")
    after = ags.proposed_terms(g.terms, new, g.currency)
    if any(x["deliver_to"] < x["deliver_from"] for x in after["lines"] if x["deliver_from"] and x["deliver_to"]):
        raise invalid("INVALID_WINDOW", "The window must end after it starts", "រយៈពេលត្រូវបញ្ចប់ក្រោយពេលចាប់ផ្តើម")
    fx = ags.effects(g.terms, after)
    if not fx["changes"]:
        raise invalid("NO_CHANGE", "The proposal changes nothing", "សំណើនេះមិនមានការផ្លាស់ប្តូរទេ")
    return new, fx


def _amendable(g: Agreement, o: Order) -> None:
    if g.status != "ACTIVE":
        raise conflict("INVALID_STATE", "Only an active agreement can be amended", "អាចកែបានតែកិច្ចសន្យាដែលមានសុពលភាព", {"current": g.status})
    if o.status not in ("PLACED", "CONFIRMED"):
        raise conflict("INVALID_STATE", "Lots are already allocated. The terms can no longer change.", "ឡូតិ៍ត្រូវបានបែងចែករួចហើយ", {"current": o.status})


async def _amending(a: Act, id: uuid.UUID) -> tuple[Agreement, Order, uuid.UUID]:
    g, o = await _locked(a, id)
    mine = a.party(o.buyer_id, o.seller_id)
    _amendable(g, o)
    return g, o, mine


@router.post("/amendments", status_code=201, tags=["amendments"])
async def create_amendment(body: AmendmentNew, a: Act = allow("agreements", "create")):
    """API-AGR-014 / FR-074: the draft already shows the changed fields and their effect."""
    g, _, mine = await _amending(a, body.agreement_id)
    new, fx = _proposal(g, body.new_terms)
    m = Amendment(doc_no=await next_doc_no(a.db, "AMD"), status="DRAFT", agreement_id=g.id, prior_hash=g.digest, new_terms=new, effects=fx, reason=body.reason, proposed_by_org=mine, proposed_at=clock.now(), created_by=a.cu.id)
    a.db.add(m)
    return await amendments.done(a, m, "CREATE", reason=body.reason)


@router.patch("/amendments/{id}", tags=["amendments"])
async def edit_amendment(id: uuid.UUID, body: AmendmentEdit, a: Act = allow("agreements", "update")):
    """API-AGR-016"""
    m = await amendments.visible(a, id)
    g, _, _ = await _amending(a, m.agreement_id)
    m = await amendments.lock(a, id)
    a.party(m.proposed_by_org, message="Only the proposing party may edit the draft")
    if m.status != "DRAFT":
        raise conflict("INVALID_STATE", "Only a draft can be edited", "អាចកែបានតែសេចក្តីព្រាង")
    check_version(m, body.row_version)
    if body.new_terms:
        m.new_terms, m.effects = _proposal(g, body.new_terms)
        m.prior_hash = g.digest
    m.reason = body.reason or m.reason
    return await amendments.done(a, m, "UPDATE")


@router.post("/amendments/{id}/submit", tags=["amendments"])
async def submit_amendment(id: uuid.UUID, body: Empty, a: Act = allow("agreements", "manage")):
    """API-AGR-017: submitting is the proposer's consent to this exact revision."""
    m = await amendments.visible(a, id)
    g, o, mine = await _amending(a, m.agreement_id)
    m = await amendments.lock(a, id)
    a.party(m.proposed_by_org, message="Only the proposing party may submit the draft")
    assert_transition(AMENDMENT_TRANSITIONS, m.status, "SUBMITTED", "Amendment")
    await ags.check_seller_authority(a, o)
    if m.prior_hash != g.digest:
        raise conflict("DIGEST_MISMATCH", "The agreement changed after this draft. Edit the draft first.", "កិច្ចសន្យាបានផ្លាស់ប្តូរក្រោយសេចក្តីព្រាងនេះ")
    if (await a.db.execute(select(Amendment.id).where(Amendment.agreement_id == g.id, Amendment.status == "SUBMITTED"))).first():
        raise conflict("DUPLICATE_PROPOSAL", "An amendment is already waiting for an answer", "មានវិសោធនកម្មកំពុងរង់ចាំចម្លើយ")
    # created_by is the person whose consent is recorded when the other party approves
    m.status, m.proposed_at, m.created_by = "SUBMITTED", clock.now(), a.cu.id
    await a.db.flush()
    await ags.notify(a, g, o, f"amendment {m.doc_no} needs your answer", f"{m.reason}. Value change {m.effects['value_change']} {g.currency}.", o.seller_id if mine == o.buyer_id else o.buyer_id)
    return await amendments.done(a, m, "SUBMIT", value_change=m.effects["value_change"])


@router.post("/amendments/{id}/approve", tags=["amendments"])
async def approve_amendment(id: uuid.UUID, body: Empty, a: Act = allow("agreements", "manage")):
    """API-AGR-018 / FR-075 / FR-078: the other party accepts the identical revision; only then anything changes."""
    m = await amendments.visible(a, id)
    g, o, pools = await _with_pool(a, m.agreement_id)
    m = await amendments.lock(a, id)
    mine = a.party(o.buyer_id, o.seller_id)
    a.trader()
    assert_transition(AMENDMENT_TRANSITIONS, m.status, "APPROVED", "Amendment")
    if mine == m.proposed_by_org:
        raise conflict("NOT_YOUR_TURN", "The other party must approve the amendment", "ភាគីម្ខាងទៀតត្រូវអនុម័តវិសោធនកម្ម")
    _amendable(g, o)
    await ags.check_seller_authority(a, o)
    if m.prior_hash != g.digest:
        raise conflict("DIGEST_MISMATCH", "The agreement changed after this proposal", "កិច្ចសន្យាបានផ្លាស់ប្តូរក្រោយសំណើនេះ")
    res = await a.find(Reservation, uuid.UUID(m.new_terms.get("line") or g.terms["lines"][0]["line"]))
    await ags.apply_amendment(a, g, o, pools[res.pool_id], m)
    m.status, m.decision_at = "APPROVED", clock.now()
    await ags.sign_revision(a, g, m, m.created_by)
    await ags.notify(a, g, o, f"amendment {m.doc_no} approved", f"Revision {g.revision} is in force.")
    return await amendments.done(a, m, "APPROVE", digest=g.digest, extra={"agreement_revision": g.revision})


@router.post("/amendments/{id}/decline", tags=["amendments"])
async def decline_amendment(id: uuid.UUID, body: WithReason, a: Act = allow("agreements", "manage")):
    """API-AGR-019: the original terms stay. The proposer may also take the proposal back."""
    m = await amendments.visible(a, id)
    g, o = await _locked(a, m.agreement_id)
    m = await amendments.lock(a, id)
    a.party(o.buyer_id, o.seller_id)
    assert_transition(AMENDMENT_TRANSITIONS, m.status, "DECLINED", "Amendment")
    m.status, m.decision_at, m.decision_note = "DECLINED", clock.now(), body.reason
    await a.db.flush()
    await ags.notify(a, g, o, f"amendment {m.doc_no} declined", "The original terms stay in force.")
    return await amendments.done(a, m, "DECLINE", reason=body.reason)


# ================================================================ schedules
schedules = Resource(router, "/schedules", Schedule, "agreements", ("API-AGR-021", "API-AGR-023", "API-AGR-027"), lambda a: None if a.is_staff else Schedule.agreement_id.in_(agreement_ids(a)),
                     search=(Schedule.destination,), filters=("agreement_id", "state", "grade"), sort=("window_start", "qty"), default_sort="window_start")


class ScheduleNew(Body):
    agreement_id: uuid.UUID
    window_start: datetime
    window_end: datetime
    qty: Qty
    destination: Optional[str] = Field(default=None, min_length=2, max_length=200)
    grade: Optional[str] = Field(default=None, max_length=20)


class ScheduleChange(Body):
    window_start: Optional[datetime] = None
    window_end: Optional[datetime] = None
    qty: Optional[Qty] = None
    destination: Optional[str] = Field(default=None, min_length=2, max_length=200)


class ScheduleEdit(ScheduleChange, Edit):
    pass


class ScheduleRevise(ScheduleChange):
    reason: Reason


async def _check_schedule(a: Act, g: Agreement, s: Schedule) -> None:
    """FR-077: inside the agreed window, and installments never exceed the latest approved quantity."""
    lines = [x for x in g.terms["lines"] if x["grade"] == s.grade]
    if not lines:
        raise invalid("INVALID_GRADE", f"The agreement covers grade {', '.join(x['grade'] for x in g.terms['lines'])}", "ចំណាត់ថ្នាក់នេះមិនមាននៅក្នុងកិច្ចសន្យាទេ")
    if s.window_end <= s.window_start:
        raise invalid("INVALID_WINDOW", "The window must end after it starts", "រយៈពេលត្រូវបញ្ចប់ក្រោយពេលចាប់ផ្តើម")
    first, last = min(x["deliver_from"] for x in lines), max(x["deliver_to"] for x in lines)
    if str(s.window_start.astimezone(clock.LOCAL_TZ).date()) < first or str(s.window_end.astimezone(clock.LOCAL_TZ).date()) > last:
        raise invalid("OUTSIDE_WINDOW", f"The agreed delivery window is {first} to {last}. Amend the agreement to move it.", f"រយៈពេលដឹកជញ្ជូនដែលបានព្រមព្រៀងគឺ {first} ដល់ {last}", {"from": first, "to": last})
    total, limit = await ags.scheduled_total(a.db, g.id, s.grade, s.id) + s.qty, ags.quantity_of(g.terms, s.grade)
    if total > limit:
        raise invalid("INSTALLMENT_EXCEEDS", f"Installments would total {jsonable(total)} of {jsonable(limit)} kg. Amend the agreement first.", f"ការដឹកជញ្ជូនសរុប {jsonable(total)} លើស {jsonable(limit)} គ.ក្រ", {"total": jsonable(total), "limit": jsonable(limit)})


async def _scheduling(a: Act, id: uuid.UUID) -> tuple[Agreement, Order]:
    g, o = await _locked(a, id)
    a.party(o.buyer_id, o.seller_id)
    if g.status not in ("SIGNED", "ACTIVE"):
        raise conflict("INVALID_STATE", "Installments need a signed agreement", "ការដឹកជញ្ជូនត្រូវការកិច្ចសន្យាដែលបានចុះហត្ថលេខា", {"current": g.status})
    return g, o


@router.post("/schedules", status_code=201, tags=["schedules"])
async def create_schedule(body: ScheduleNew, a: Act = allow("agreements", "create")):
    """API-AGR-022 / FR-076"""
    g, _ = await _scheduling(a, body.agreement_id)
    s = Schedule(agreement_id=g.id, window_start=utc(body.window_start), window_end=utc(body.window_end), qty=body.qty, destination=body.destination or g.terms["location"],
                 grade=body.grade or g.terms["lines"][0]["grade"], created_by=a.cu.id)
    await _check_schedule(a, g, s)
    a.db.add(s)
    return await schedules.done(a, s, "CREATE", qty=s.qty)


@router.patch("/schedules/{id}", tags=["schedules"])
async def edit_schedule(id: uuid.UUID, body: ScheduleEdit, a: Act = allow("agreements", "update")):
    """API-AGR-024: drafts only."""
    s = await schedules.visible(a, id)
    g, _ = await _scheduling(a, s.agreement_id)
    s = await schedules.lock(a, id)
    if s.state != "DRAFT":
        raise conflict("INVALID_STATE", "Use revise for a confirmed installment", "សូមប្រើការកែសម្រួលសម្រាប់ការដឹកជញ្ជូនដែលបានបញ្ជាក់")
    patch(s, body)
    await _check_schedule(a, g, s)
    return await schedules.done(a, s, "UPDATE", qty=s.qty)


@router.post("/schedules/{id}/schedule", tags=["schedules"])
async def confirm_schedule(id: uuid.UUID, body: Empty, a: Act = allow("agreements", "manage")):
    """API-AGR-025 / FR-076"""
    s = await schedules.visible(a, id)
    g, o = await _scheduling(a, s.agreement_id)
    s = await schedules.lock(a, id)
    if s.state != "DRAFT":
        raise conflict("INVALID_STATE", f"The installment is {s.state.lower()}", "ការដឹកជញ្ជូននេះបានបញ្ជាក់រួចហើយ", {"current": s.state})
    await _check_schedule(a, g, s)
    s.state = "SCHEDULED"
    await a.db.flush()
    await ags.notify(a, g, o, f"installment of {jsonable(s.qty)} kg scheduled", s.destination)
    return await schedules.done(a, s, "SCHEDULE", state=s.state)


@router.post("/schedules/{id}/revise", tags=["schedules"])
async def revise_schedule(id: uuid.UUID, body: ScheduleRevise, a: Act = allow("agreements", "manage")):
    """API-AGR-026 / FR-077: moves within the signed window and quantity. Anything beyond needs an amendment."""
    from app.services.fulfilment_service import schedule_in_use

    s = await schedules.visible(a, id)
    g, o = await _scheduling(a, s.agreement_id)
    s = await schedules.lock(a, id)
    if s.state not in ("DRAFT", "SCHEDULED") or await schedule_in_use(a.db, s.id):
        raise conflict("INVALID_STATE", "This installment is already on its way", "ការដឹកជញ្ជូននេះកំពុងដំណើរការ")
    old = {"qty": s.qty, "window_start": s.window_start, "window_end": s.window_end, "destination": s.destination}
    for k, v in body.model_dump(exclude_none=True, exclude={"reason"}).items():
        setattr(s, k, utc(v) if isinstance(v, datetime) else v)
    await _check_schedule(a, g, s)
    s.revision += 1
    await a.audit("REVISE", s, reason=body.reason, old=old, qty=s.qty)
    await ags.notify(a, g, o, "installment changed", body.reason)
    await a.db.commit()
    return ok(await schedules.one(a, s))


__all__ = ["router", "agreements"]
