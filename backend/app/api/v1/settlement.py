"""M13 Deposits and final settlement: intents, payments, invoices, refunds."""
from datetime import timedelta
from decimal import Decimal
from typing import Any, Optional, Sequence
import uuid

from fastapi import APIRouter, Response
from pydantic import Field
from sqlalchemy import select

from app.api.v1.farming import Empty
from app.api.v1.orders import order_scope, orders
from app.core import clock
from app.core.act import Act, allow, check_version, invalid, mandate_invalid
from app.core.config import get_settings
from app.core.exceptions import conflict, forbidden
from app.models.finance import INTENT_TRANSITIONS, INVOICE_TRANSITIONS, REFUND_TRANSITIONS, Intent, Invoice, Payment, Refund
from app.models.fulfilment import Dispute
from app.models.kf_base import ZERO
from app.models.trade import Order
from app.schemas.common import ok
from app.services import alerts
from app.services import finance_service as fin
from app.services.common import assert_transition, get_system_settings
from app.services.export_service import render_document_pdf
from app.services.resource import Body, Edit, Money, Reason, Resource, add_labels, jsonable, next_doc_no, serialize

router = APIRouter()
FINANCE = ("FINANCE_OFFICER", "SUPER_ADMIN")
Amount0 = Field(default=None, ge=0, max_digits=18, decimal_places=4)
Ref = Field(default=None, min_length=3, max_length=255)


def order_ids(a: Act):
    return select(Order.id).where(order_scope(a))


def _finance(a: Act) -> None:
    if a.cu.role_code not in FINANCE:
        raise forbidden("Only a finance officer may do this")


async def _sides(a: Act, rows: Sequence[Any]) -> dict[uuid.UUID, Order]:
    return {o.id: o for o in (await a.db.execute(select(Order).where(Order.id.in_([r.order_id for r in rows])))).scalars().all()} if rows else {}


def _side(a: Act, o: Order) -> Optional[str]:
    return "BUYER" if o.buyer_id == a.org_id else "SELLER" if o.seller_id == a.org_id else None


# ================================================================ intents
async def intent_view(a: Act, rows: Sequence[Intent]) -> list[dict[str, Any]]:
    trades = await _sides(a, rows)
    out = []
    for i in rows:
        late = i.status == "PENDING" and i.expires_at <= clock.now()
        out.append({**serialize(i), "overdue": late, "my_side": _side(a, trades[i.order_id]), "pay_text": f"{i.receiver_ref} | {jsonable(i.amount)} {i.currency} | {i.external_ref}" if i.status == "PENDING" and not late else None})
    return await add_labels(a.db, out)


intents = Resource(router, "/intents", Intent, "settlement", ("API-PAY-001", "API-PAY-002", "API-PAY-005"), lambda a: None if a.is_staff else Intent.order_id.in_(order_ids(a)), intent_view,
                   search=(Intent.doc_no, Intent.external_ref), filters=("status", "order_id", "purpose", "provider"), sort=("expires_at", "amount", "doc_no"))


class Generate(Body):
    order_id: uuid.UUID
    purpose: str = Field(pattern="^(DEPOSIT|BALANCE)$")
    provider: str = Field(default="KHQR", pattern="^(KHQR|CASH)$")


class ReconcileIntent(Body):
    action: str = Field(default="CHECK", pattern="^(CHECK|APPLY|REFUND|FAIL)$")
    reason: Optional[str] = Field(default=None, min_length=3, max_length=500)


@router.post("/intents/generate", tags=["intents"])
async def generate_intent(body: Generate, a: Act = allow("settlement", "manage")):
    """API-PAY-004 / FR-104: one exact request. Repeating it returns the open one."""
    o = await orders.lock(a, body.order_id) if a.is_staff or a.cu.has_permission("orders", "view") else await a.lock(Order, body.order_id)
    if not a.is_staff:
        a.party(o.buyer_id, o.seller_id)
    cfg = get_settings()
    i = await fin.generate_intent(a, o, body.purpose, body.provider, cfg.PAYMENT_RECEIVER_REF, clock.now() + timedelta(minutes=cfg.INTENT_MINUTES))
    await alerts.queue(a.db, await alerts.members(a.db, o.buyer_id), kind="PAYMENT", title=f"{i.doc_no}: {jsonable(i.amount)} {i.currency} to pay", message=f"{i.purpose.title()} for {o.doc_no}", href=f"/pay/intents?open={i.id}", entity=i, key=f"intent:{i.id}")
    await a.db.commit()
    return ok(await intents.one(a, i))


@router.post("/intents/{id}/reconcile", tags=["intents"])
async def reconcile_intent(id: uuid.UUID, body: ReconcileIntent, a: Act = allow("settlement", "manage")):
    """API-PAY-003 / FR-105: closes an expired request. Finance decides about a late transfer; capacity never returns."""
    i = await intents.visible(a, id)
    o = await a.lock(Order, i.order_id)
    i = await intents.lock(a, id)
    if body.action == "CHECK":
        if i.status == "PENDING" and i.expires_at <= clock.now() and not await fin.expire_if_due(a, i):
            raise conflict("RECEIPT_UNCONFIRMED", "A recorded receipt waits for confirmation", "បង្កាន់ដៃដែលបានកត់ត្រាកំពុងរង់ចាំការបញ្ជាក់")
        await a.db.commit()
        return ok(await intents.one(a, i))
    _finance(a)
    if not body.reason:
        raise invalid("REASON_REQUIRED", "Enter a reason", "សូមបញ្ចូលមូលហេតុ")
    if body.action == "FAIL":
        assert_transition(INTENT_TRANSITIONS, i.status, "FAILED", "Intent")
        i.status = "FAILED"
        return await intents.done(a, i, "FAIL", reason=body.reason)
    p = (await a.db.execute(select(Payment).where(Payment.intent_id == i.id, Payment.result.in_(("REVIEW", "MISMATCH")), Payment.resolved_at.is_(None)).with_for_update())).scalars().first()
    if p is None:
        raise conflict("NOTHING_TO_REVIEW", "No late or odd transfer waits on this request", "មិនមានការផ្ទេរប្រាក់ដែលត្រូវពិនិត្យទេ")
    if body.action == "APPLY":
        if p.result == "MISMATCH" or p.currency != i.currency or p.amount != i.amount:
            raise conflict("AMOUNT_MISMATCH", "Only an exact transfer can be applied. Refund this one.", "អាចអនុវត្តបានតែការផ្ទេរប្រាក់ដែលត្រឹមត្រូវ។ សូមសងប្រាក់នេះវិញ។")
        open_deposit = p.purpose == "DEPOSIT" and o.status in ("PLACED", "CONFIRMED") and await fin.agreement_service.live_agreement(a.db, o.id, "SIGNED")
        v = await a.find(Invoice, i.invoice_id) if i.invoice_id else None
        if not open_deposit and not (v and v.status == "ISSUED" and v.due - v.paid >= p.amount):
            raise conflict("INVALID_STATE", "The trade no longer needs this transfer. Refund it.", "ជំនួញនេះលែងត្រូវការការផ្ទេរប្រាក់នេះទៀតហើយ។ សូមសងវិញ។")
        p.resolved_at, p.resolution = clock.now(), "APPLIED"
        await a.db.flush()
        await fin.apply_payment(a, p, o)
        await a.audit("APPLY", p, reason=body.reason)
    else:
        p.resolved_at, p.resolution = clock.now(), "REFUND"
        await a.db.flush()
        await fin.open_refund(a, p, o, await fin.refundable(a.db, p, o), body.reason)
    return await intents.done(a, i, body.action, reason=body.reason)


# ================================================================ payments
async def payment_view(a: Act, rows: Sequence[Payment]) -> list[dict[str, Any]]:
    trades = await _sides(a, rows)
    out = []
    for p in rows:
        o = trades[p.order_id]
        state = p.resolution and f"RESOLVED_{p.resolution}" or p.result or "UNCONFIRMED"
        out.append({**serialize(p), "state": state, "my_side": _side(a, o), "refundable": jsonable(await fin.refundable(a.db, p, o)),
                    "can_verify": p.confirmed_at is None and p.actor_id != a.cu.id and (a.cu.role_code in FINANCE or (p.method == "CASH" and o.seller_id == a.org_id))})
    return await add_labels(a.db, out)


payments = Resource(router, "/payments", Payment, "settlement", ("API-PAY-006", "API-PAY-007", ""), lambda a: None if a.is_staff else Payment.order_id.in_(order_ids(a)), payment_view,
                    search=(Payment.transfer_ref,), filters=("order_id", "intent_id", "method", "result", "purpose"), sort=("confirmed_at", "amount"))


class PaymentNew(Body):
    intent_id: uuid.UUID
    method: str = Field(pattern="^(CASH|TRANSFER)$")
    amount: Money
    currency: Optional[str] = Field(default=None, pattern="^(USD|KHR)$")
    transfer_ref: str = Field(min_length=3, max_length=120)
    receiver_ref: Optional[str] = Field(default=None, min_length=3, max_length=120)
    evidence_ref: Optional[str] = Ref


class VerifyPayment(Body):
    statement_ref: str = Field(min_length=3, max_length=255, description="Bank statement line or cash count")


@router.post("/payments/record", tags=["payments"])
async def record_payment(body: PaymentNew, a: Act = allow("settlement", "manage")):
    """API-PAY-009 / FR-106: a claim with evidence. A screenshot has no financial effect until it is confirmed."""
    i = await intents.visible(a, body.intent_id)
    o = await a.lock(Order, i.order_id)
    if not a.is_staff:
        a.party(o.buyer_id, o.seller_id)
    ref, receiver, provider = body.transfer_ref.strip().upper(), body.receiver_ref or i.receiver_ref, "CASH" if body.method == "CASH" else i.provider
    seen = await fin.transfer_of(a.db, provider, receiver, ref)
    if seen is not None:
        if seen.intent_id == i.id and seen.amount == body.amount:
            return ok(await payments.one(a, seen))
        raise conflict("DUPLICATE_TRANSFER", "This transfer reference is already recorded", "លេខយោងនៃការផ្ទេរប្រាក់នេះបានកត់ត្រារួចហើយ")
    p = Payment(intent_id=i.id, order_id=o.id, purpose=i.purpose, method=body.method, amount=body.amount, currency=body.currency or i.currency, transfer_ref=ref, receiver_ref=receiver, provider=provider,
                evidence_ref=body.evidence_ref, actor_id=a.cu.id, received_at=clock.now(), created_by=a.cu.id)
    a.db.add(p)
    await a.db.flush()
    who = [*await alerts.role_users(a.db, "FINANCE_OFFICER"), *(await alerts.members(a.db, o.seller_id) if body.method == "CASH" else [])]
    await alerts.queue(a.db, [u for u in who if u != a.cu.id], kind="PAYMENT", title=f"{o.doc_no}: confirm {jsonable(p.amount)} {p.currency}", message=f"{p.method.title()}, reference {p.transfer_ref}", href=f"/pay/payments?open={p.id}", entity=p)
    return await payments.done(a, p, "RECORD", amount=p.amount, transfer_ref=p.transfer_ref)


@router.post("/payments/{id}/verify", tags=["payments"])
async def verify_payment(id: uuid.UUID, body: VerifyPayment, a: Act = allow("settlement", "manage")):
    """API-PAY-008 / FR-106 / FR-107: independent confirmation against the statement or the counted cash."""
    p = await payments.visible(a, id)
    o = await a.find(Order, p.order_id)
    if a.cu.role_code not in FINANCE and not (p.method == "CASH" and a.org_id == o.seller_id):
        raise mandate_invalid("Finance confirms transfers. The seller may confirm cash it received.", "ផ្នែកហិរញ្ញវត្ថុបញ្ជាក់ការផ្ទេរប្រាក់។ អ្នកលក់អាចបញ្ជាក់សាច់ប្រាក់ដែលបានទទួល។")
    if p.confirmed_at is None and p.actor_id == a.cu.id:
        raise forbidden("A different person must confirm the receipt (segregation of duties)")
    await fin.confirm_payment(a, p, body.statement_ref, a.cu.id)
    await a.db.commit()
    return ok(await payments.one(a, p))


# ================================================================ invoices
async def invoice_view(a: Act, rows: Sequence[Invoice]) -> list[dict[str, Any]]:
    trades = await _sides(a, rows)
    newer = {p: (str(i), n) for p, i, n in (await a.db.execute(select(Invoice.adjusts_id, Invoice.id, Invoice.doc_no).where(Invoice.adjusts_id.in_([v.id for v in rows])))).all()} if rows else {}
    codes = {i: n for i, n in (await a.db.execute(select(Invoice.id, Invoice.doc_no).where(Invoice.id.in_([v.adjusts_id for v in rows if v.adjusts_id])))).all()} if rows else {}
    out = []
    for v in rows:
        o = trades[v.order_id]
        out.append({**serialize(v), "buyer_id": str(o.buyer_id), "seller_id": str(o.seller_id), "outstanding": jsonable(max(ZERO, v.due - v.paid) if v.status in ("DRAFT", "ISSUED") else ZERO), "my_side": _side(a, o),
                    "adjusts_label": codes.get(v.adjusts_id), "adjusted_by_label": newer.get(v.id, (None, None))[1]})
    return await add_labels(a.db, out)


invoices = Resource(router, "/invoices", Invoice, "settlement", ("API-PAY-010", "API-PAY-012", "API-PAY-016"),
                    lambda a: None if a.is_staff else (Invoice.order_id.in_(order_ids(a)), Invoice.status != "DRAFT"), invoice_view,
                    search=(Invoice.doc_no,), filters=("status", "order_id", "currency"), sort=("issued_at", "due", "doc_no"))


class InvoiceNew(Body):
    order_id: uuid.UUID
    freight: Optional[Decimal] = Amount0
    tax: Optional[Decimal] = Amount0


class InvoiceEdit(Edit):
    freight: Optional[Decimal] = Amount0
    tax: Optional[Decimal] = Amount0


class InvoiceAdjust(Body):
    freight: Optional[Decimal] = Amount0
    tax: Optional[Decimal] = Amount0
    reason: Reason


async def _ready(a: Act, o: Order) -> None:
    if o.status not in ("DELIVERED", "DISPUTED"):
        raise conflict("INVALID_STATE", "The order is not fully delivered", "ការបញ្ជាទិញមិនទាន់បានដឹកជញ្ជូនគ្រប់ចំនួនទេ", {"current": o.status})


async def _unresolved(a: Act, o: Order, p: dict[str, Any]) -> None:
    """FR-093: final billing waits for every kilogram."""
    if p["uninspected"] > 0:
        raise conflict("INSPECTION_REQUIRED", f"{jsonable(p['uninspected'])} kg has no final decision", f"{jsonable(p['uninspected'])} គ.ក្រ មិនទាន់មានសេចក្តីសម្រេចចុងក្រោយ", {"uninspected": jsonable(p["uninspected"])})
    if p["pending"] > 0 or (await a.db.execute(select(Dispute.id).where(Dispute.order_id == o.id, Dispute.status != "RESOLVED"))).first():
        raise conflict("PENDING_QUANTITY", f"{jsonable(p['pending'])} kg is still pending", f"{jsonable(p['pending'])} គ.ក្រ នៅរង់ចាំ", {"pending": jsonable(p["pending"])})


@router.post("/invoices", status_code=201, tags=["invoices"])
async def create_invoice(body: InvoiceNew, a: Act = allow("settlement", "create")):
    """API-PAY-011 / FR-108: calculated from final decisions, delivered freight and the confirmed deposit."""
    o = await a.lock(Order, body.order_id)
    await _ready(a, o)
    if (await a.db.execute(select(Invoice.id).where(Invoice.order_id == o.id))).first():
        raise conflict("DUPLICATE_INVOICE", "This order already has an invoice. Adjust it instead.", "ការបញ្ជាទិញនេះមានវិក្កយបត្ររួចហើយ។ សូមកែតម្រូវជំនួសវិញ។")
    v = Invoice(doc_no=await next_doc_no(a.db, "INV"), status="DRAFT", order_id=o.id, tax=body.tax or ZERO, currency=o.currency, created_by=a.cu.id)
    p = await fin.fill_invoice(a.db, v, o, body.freight)
    a.db.add(v)
    return await invoices.done(a, v, "CREATE", due=v.due, extra=jsonable({"pending": p["pending"], "uninspected": p["uninspected"]}))


@router.patch("/invoices/{id}", tags=["invoices"])
async def edit_invoice(id: uuid.UUID, body: InvoiceEdit, a: Act = allow("settlement", "update")):
    """API-PAY-013 / FR-109: drafts only. An issued invoice is never overwritten."""
    v = await invoices.visible(a, id)
    o = await a.lock(Order, v.order_id)
    v = await invoices.lock(a, id)
    if v.status != "DRAFT":
        raise conflict("INVALID_STATE", "An issued invoice changes only through an adjustment", "វិក្កយបត្រដែលបានចេញអាចកែបានតែតាមការកែតម្រូវ", {"current": v.status})
    check_version(v, body.row_version)
    v.tax = body.tax if body.tax is not None else v.tax
    await fin.fill_invoice(a.db, v, o, body.freight if body.freight is not None else v.freight)
    return await invoices.done(a, v, "UPDATE", due=v.due)


@router.post("/invoices/{id}/issue", tags=["invoices"])
async def issue_invoice(id: uuid.UUID, body: Empty, a: Act = allow("settlement", "manage")):
    """API-PAY-014: recalculated once more under lock, then frozen."""
    _finance(a)
    v = await invoices.visible(a, id)
    o = await a.lock(Order, v.order_id)
    v = await invoices.lock(a, id)
    assert_transition(INVOICE_TRANSITIONS, v.status, "ISSUED", "Invoice")
    await _ready(a, o)
    await _unresolved(a, o, await fin.fill_invoice(a.db, v, o, v.freight))
    v.status, v.issued_at = "ISSUED", clock.now()
    await a.audit("ISSUE", v, due=v.due, deposit=v.deposit)
    await alerts.queue(a.db, await alerts.members(a.db, o.buyer_id, o.seller_id), kind="INVOICE", title=f"{v.doc_no}: {jsonable(v.due)} {v.currency} due for {o.doc_no}", message=f"{jsonable(v.accepted_qty)} kg accepted, deposit {jsonable(v.deposit)} applied", href=f"/pay/invoices?open={v.id}", entity=v)
    await fin.settle_if_paid(a, v, o)
    await a.db.commit()
    return ok(await invoices.one(a, v))


@router.post("/invoices/{id}/adjust", tags=["invoices"])
async def adjust_invoice(id: uuid.UUID, body: InvoiceAdjust, a: Act = allow("settlement", "manage")):
    """API-PAY-015 / FR-109: a linked document replaces the amounts. The original stays as issued."""
    _finance(a)
    v = await invoices.visible(a, id)
    o = await a.lock(Order, v.order_id)
    v = await invoices.lock(a, id)
    assert_transition(INVOICE_TRANSITIONS, v.status, "ADJUSTED", "Invoice")
    if (await a.db.execute(select(Intent.id).where(Intent.invoice_id == v.id, Intent.status == "PENDING"))).first():
        raise conflict("INTENT_OPEN", "A payment request for this invoice is open. Reconcile it first.", "មានសំណើបង់ប្រាក់បើកសម្រាប់វិក្កយបត្រនេះ។ សូមផ្ទៀងផ្ទាត់ជាមុន។")
    n = Invoice(doc_no=await next_doc_no(a.db, "INV"), status="ISSUED", order_id=o.id, tax=body.tax if body.tax is not None else v.tax, currency=v.currency, adjusts_id=v.id, revision=v.revision + 1, reason=body.reason, paid=v.paid, issued_at=clock.now(), created_by=a.cu.id)
    p = await fin.fill_invoice(a.db, n, o, body.freight if body.freight is not None else v.freight)
    await _unresolved(a, o, p)
    if n.due < n.paid:
        raise invalid("PAID_EXCEEDS", f"The buyer already paid {jsonable(n.paid)}", f"អ្នកទិញបានបង់ {jsonable(n.paid)} រួចហើយ")
    v.status = "ADJUSTED"
    await a.audit("ADJUST", v, reason=body.reason, replaced_by=n.doc_no)
    a.db.add(n)
    await a.audit("ISSUE", n, reason=body.reason, due=n.due, adjusts=v.doc_no)
    await alerts.queue(a.db, await alerts.members(a.db, o.buyer_id, o.seller_id), kind="INVOICE", title=f"{n.doc_no} replaces {v.doc_no}: {jsonable(n.due)} {n.currency} due", message=body.reason, href=f"/pay/invoices?open={n.id}", entity=n)
    await fin.settle_if_paid(a, n, o)
    await a.db.commit()
    return ok(await invoices.one(a, n))


@router.get("/invoices/{id}/statement", tags=["invoices"])
async def settlement_statement(id: uuid.UUID, a: Act = allow("settlement", "view")):
    """Appendix K settlement statement (PDF)."""
    v = await invoices.visible(a, id)
    d, cfg = await invoices.one(a, v), await get_system_settings(a.db)
    paid = (await a.db.execute(select(Payment).where(Payment.order_id == v.order_id, Payment.confirmed_at.is_not(None)).order_by(Payment.confirmed_at))).scalars().all()
    cur = v.currency
    pdf = render_document_pdf(
        title="SETTLEMENT STATEMENT", subtitle=f"{v.doc_no} · {v.status}", org_name=cfg.org_name_en, org_info=cfg.address,
        meta_lines=[("Order", d["order_label"]), ("Seller", d["seller_label"]), ("Buyer", d["buyer_label"]), ("Issued", v.issued_at.astimezone(clock.LOCAL_TZ).strftime("%d %b %Y") if v.issued_at else "-"),
                    *([("Adjusts", f"{d['adjusts_label']}: {v.reason}")] if v.adjusts_id else []),
                    *[(f"{p.purpose.title()} received", f"{jsonable(p.amount)} {p.currency}, {p.method}, reference {p.transfer_ref}, {p.result}") for p in paid]],
        headers=["Produce", "Grade", "Accepted (kg)", f"Price ({cur}/kg)", f"Amount ({cur})"], rows=[[f"{x['produce']} / {x['produce_km']}", x["grade"], x["quantity"], x["unit_price"], x["amount"]] for x in v.lines],
        totals=[("Merchandise", jsonable(v.merchandise)), ("Freight", jsonable(v.freight)), ("Tax", jsonable(v.tax)), ("Less deposit", f"-{jsonable(v.deposit)}"), (f"Due ({cur})", jsonable(v.due)), ("Paid", jsonable(v.paid)), (f"Outstanding ({cur})", d["outstanding"])],
        footer_note="Only accepted weight is payable.")
    return Response(bytes(pdf), media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{v.doc_no}.pdf"', "Cache-Control": "private, no-store"})


# ================================================================ refunds
async def refund_view(a: Act, rows: Sequence[Refund]) -> list[dict[str, Any]]:
    return await add_labels(a.db, [{**serialize(r), "requested_by_me": r.requested_by == a.cu.id} for r in rows])


refunds = Resource(router, "/refunds", Refund, "settlement", ("API-PAY-017", "API-PAY-019", "API-PAY-023"), lambda a: None if a.is_staff else Refund.order_id.in_(order_ids(a)), refund_view,
                   search=(Refund.doc_no, Refund.payout_ref, Refund.reason), filters=("status", "payment_id", "order_id"), sort=("amount", "doc_no"))


class RefundNew(Body):
    payment_id: uuid.UUID
    amount: Money
    reason: Reason


class RefundEdit(Edit):
    amount: Optional[Money] = None
    reason: Optional[Reason] = None


class ReconcileRefund(Body):
    result: str = Field(pattern="^(SUBMITTED|PAID|UNCERTAIN|FAILED)$")
    payout_ref: Optional[str] = Field(default=None, min_length=3, max_length=120)
    note: Optional[str] = Field(default=None, max_length=500)


async def _limit(a: Act, p: Payment, o: Order, amount: Decimal, own: Decimal = ZERO) -> None:
    left = await fin.refundable(a.db, p, o) + own
    if amount > left:
        raise invalid("REFUND_EXCEEDS", f"Only {jsonable(left)} {p.currency} can be refunded", f"អាចសងវិញបានតែ {jsonable(left)} {p.currency}", {"available": jsonable(left)})


@router.post("/refunds", status_code=201, tags=["refunds"])
async def create_refund(body: RefundNew, a: Act = allow("settlement", "create")):
    """API-PAY-018 / FR-110"""
    p = await payments.visible(a, body.payment_id)
    o = await a.lock(Order, p.order_id)
    if p.confirmed_at is None:
        raise conflict("INVALID_STATE", "The receipt is not confirmed", "បង្កាន់ដៃមិនទាន់បានបញ្ជាក់ទេ")
    await _limit(a, p, o, body.amount)
    r = await fin.open_refund(a, p, o, body.amount, body.reason)
    await a.db.commit()
    return ok(await refunds.one(a, r))


async def _refund(a: Act, id: uuid.UUID) -> tuple[Refund, Payment, Order]:
    r = await refunds.visible(a, id)
    o = await a.lock(Order, r.order_id)
    return await refunds.lock(a, id), await a.lock(Payment, r.payment_id), o


@router.patch("/refunds/{id}", tags=["refunds"])
async def edit_refund(id: uuid.UUID, body: RefundEdit, a: Act = allow("settlement", "update")):
    """API-PAY-020: before approval only."""
    r, p, o = await _refund(a, id)
    if r.status != "REQUESTED":
        raise conflict("INVALID_STATE", "An approved refund cannot change", "ការសងប្រាក់ដែលបានអនុម័តមិនអាចកែបានទេ", {"current": r.status})
    check_version(r, body.row_version)
    if body.amount is not None:
        await _limit(a, p, o, body.amount, r.amount)
        r.amount, r.requested_by = body.amount, a.cu.id  # whoever sets the amount cannot approve it
    r.reason = body.reason or r.reason
    return await refunds.done(a, r, "UPDATE", amount=r.amount)


@router.post("/refunds/{id}/approve", tags=["refunds"])
async def approve_refund(id: uuid.UUID, body: Empty, a: Act = allow("settlement", "manage")):
    """API-PAY-021 / FR-110 / SEC-18: independent approval, with the remaining balance checked again under lock."""
    _finance(a)
    r, p, o = await _refund(a, id)
    assert_transition(REFUND_TRANSITIONS, r.status, "APPROVED", "Refund")
    if r.requested_by == a.cu.id:
        raise forbidden("A different finance officer must approve the refund (segregation of duties)")
    await _limit(a, p, o, r.amount, r.amount)
    r.status, r.approved_by, o.deposit_reviewed_by = "APPROVED", a.cu.id, a.cu.id
    return await refunds.done(a, r, "APPROVE", reason=body.note, amount=r.amount)


@router.post("/refunds/{id}/reconcile", tags=["refunds"])
async def reconcile_refund(id: uuid.UUID, body: ReconcileRefund, a: Act = allow("settlement", "manage")):
    """API-PAY-022 / FR-111: records what the provider reports. An uncertain payout is never sent again before it is settled."""
    _finance(a)
    r, _, o = await _refund(a, id)
    ref = body.payout_ref.strip().upper() if body.payout_ref else None
    if r.status == body.result and (ref is None or ref == r.payout_ref):
        return ok(await refunds.one(a, r))  # duplicate confirmation
    assert_transition(REFUND_TRANSITIONS, r.status, body.result, "Refund")
    if body.result == "SUBMITTED" and not ref:
        raise invalid("PAYOUT_REF_REQUIRED", "Enter the payout reference", "សូមបញ្ចូលលេខយោងនៃការបង់ប្រាក់")
    if ref and r.payout_ref and ref != r.payout_ref:
        raise conflict("PAYOUT_MISMATCH", f"This refund was submitted as {r.payout_ref}", f"ការសងប្រាក់នេះត្រូវបានដាក់ស្នើជា {r.payout_ref}")
    if ref and r.payout_ref is None:
        if (await a.db.execute(select(Refund.id).where(Refund.payout_ref == ref))).first():
            raise conflict("DUPLICATE_PAYOUT", "This payout reference belongs to another refund", "លេខយោងនេះជារបស់ការសងប្រាក់ផ្សេង")
        r.payout_ref = ref
    r.status = body.result
    if body.result == "PAID":
        r.paid_at = clock.now()
        await a.db.flush()
        await alerts.queue(a.db, await alerts.members(a.db, o.buyer_id, o.seller_id), kind="REFUND", title=f"{r.doc_no}: {jsonable(r.amount)} {r.currency} refunded", message=f"Reference {r.payout_ref}", href=f"/pay/refunds?open={r.id}", entity=r, key=f"refund:{r.id}")
    return await refunds.done(a, r, body.result, reason=body.note, payout_ref=r.payout_ref)


# ================================================================ workspace
@router.get("/workspace/reconciliation", tags=["workspace"])
async def trade_reconciliation(order_id: uuid.UUID, a: Act = allow("settlement", "view")):
    """UI-PAY-05: ordered, delivered, accepted and paid, side by side for one order."""
    o = (await a.db.execute(select(Order).where(Order.id == order_id, *([] if a.is_staff else [order_scope(a)])))).scalar_one_or_none()
    if o is None:
        from app.core.act import unavailable

        raise unavailable()
    p = await fin.payable(a.db, o)
    rows = {k: (await a.db.execute(select(m).where(m.order_id == o.id, *extra).order_by(m.created_at))).scalars().all() for k, m, extra in (
        ("intents", Intent, []), ("payments", Payment, []), ("invoices", Invoice, [] if a.is_staff else [Invoice.status != "DRAFT"]), ("refunds", Refund, []))}
    views = {"intents": intent_view, "payments": payment_view, "invoices": invoice_view, "refunds": refund_view}
    head = (await add_labels(a.db, [{"order_id": str(o.id), "buyer_id": str(o.buyer_id), "seller_id": str(o.seller_id)}]))[0]
    from app.models.trade import OrderLine

    lines = (await a.db.execute(select(OrderLine).where(OrderLine.order_id == o.id).order_by(OrderLine.revision))).scalars().all()
    received = sum((x.amount for x in rows["payments"] if x.result == "APPLIED" or x.resolution == "APPLIED"), ZERO)
    return ok({**head, "status": o.status, "currency": o.currency, **jsonable({
        "original": sum((x.qty for x in lines if x.revision == 1), ZERO), "agreed": sum((x.qty for x in lines if x.state == "CURRENT"), ZERO), "delivered": p["delivered"], "accepted": p["accepted"], "rejected": p["rejected"], "pending": p["pending"],
        "merchandise": p["merchandise"], "freight": p["freight"], "received": received, "refunded": sum((x.amount for x in rows["refunds"] if x.status == "PAID"), ZERO), "unused_deposit": await fin.unused_advance(a.db, o)}),
        **{k: await views[k](a, v) for k, v in rows.items()}})


__all__ = ["router"]
