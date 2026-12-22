"""Deposits, receipts, invoices and refunds (SRS 6.10, BR-PAY-01 to 04). Money moves only under the order lock."""
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.act import Act
from app.core.exceptions import conflict
from app.models import row_security
from app.models.contract import Agreement
from app.models.finance import INTENT_TRANSITIONS, INVOICE_TRANSITIONS, Intent, Invoice, Payment, Refund
from app.models.fulfilment import Cargo, Decision, Inspection, Shipment
from app.models.kf_base import ZERO
from app.models.trade import ORDER_TRANSITIONS, Allocation, Order, OrderLine
from app.services import agreement_service, alerts
from app.services.capacity import line_total
from app.services.common import assert_transition
from app.services.resource import jsonable, next_doc_no

OPEN_INVOICES = ("ISSUED", "SETTLED")


async def _sum(db: AsyncSession, column: Any, *where: Any) -> Decimal:
    await db.flush()
    return Decimal(str((await db.execute(select(func.coalesce(func.sum(column), 0)).where(*where))).scalar()))


# ---------------------------------------------------------------- balances
async def unused_advance(db: AsyncSession, order: Order, skip_invoice: Optional[uuid.UUID] = None) -> Decimal:
    """FR-112: confirmed deposits less what an invoice already used and what was refunded."""
    used = await _sum(db, Invoice.deposit, Invoice.order_id == order.id, Invoice.status.in_(OPEN_INVOICES), Invoice.id.not_in(select(Invoice.adjusts_id).where(Invoice.adjusts_id.is_not(None))), *([Invoice.id != skip_invoice] if skip_invoice else []))
    back = await _sum(db, Refund.amount, Refund.payment_id == Payment.id, Payment.order_id == order.id, Payment.purpose == "DEPOSIT", Payment.result == "APPLIED", Refund.status != "FAILED")
    late = await _sum(db, Refund.amount, Refund.payment_id == Payment.id, Payment.order_id == order.id, Payment.purpose == "DEPOSIT", Payment.resolution == "APPLIED", Refund.status != "FAILED")
    return order.advance_received - used - back - late


async def refundable(db: AsyncSession, p: Payment, order: Order) -> Decimal:
    """FR-110: never more than this receipt, and never money an invoice already used."""
    if p.confirmed_at is None:
        return ZERO
    left = p.amount - await _sum(db, Refund.amount, Refund.payment_id == p.id, Refund.status != "FAILED")
    if p.result == "APPLIED" or p.resolution == "APPLIED":
        return min(left, await unused_advance(db, order)) if p.purpose == "DEPOSIT" else ZERO
    return left


async def request_refunds(a: Act, order: Order, amount: Decimal, reason: str) -> list[Refund]:
    """Opens refund reviews for an unused deposit. A finance officer other than the requester approves them."""
    out: list[Refund] = []
    rows = (await a.db.execute(select(Payment).where(Payment.order_id == order.id, Payment.purpose == "DEPOSIT", Payment.confirmed_at.is_not(None)).order_by(Payment.created_at.desc()))).scalars().all()
    for p in rows:
        if amount <= 0:
            break
        if p.result != "APPLIED" and p.resolution != "APPLIED":
            continue
        take = min(amount, await refundable(a.db, p, order))
        if take > 0:
            out.append(await open_refund(a, p, order, take, reason))
            amount -= take
    return out


async def open_refund(a: Act, p: Payment, order: Order, amount: Decimal, reason: str) -> Refund:
    r = Refund(doc_no=await next_doc_no(a.db, "RFD"), status="REQUESTED", payment_id=p.id, order_id=order.id, reason=reason, amount=amount, currency=p.currency, requested_by=a.cu.id, created_by=a.cu.id)
    a.db.add(r)
    await a.audit("REQUEST", r, reason=reason, amount=amount)
    await alerts.queue(a.db, await alerts.role_users(a.db, "FINANCE_OFFICER"), kind="REFUND", title=f"{r.doc_no}: refund of {jsonable(amount)} {r.currency} to review", message=reason, href=f"/pay/refunds?open={r.id}", entity=r)
    return r


# ---------------------------------------------------------------- what the buyer owes
async def final_decisions(db: AsyncSession, order_id: uuid.UUID) -> list[tuple[Inspection, Decision]]:
    await db.flush()
    stmt = select(Inspection, Decision).join(Decision, Decision.inspection_id == Inspection.id).where(Inspection.order_id == order_id, Decision.state == "FINAL").order_by(Inspection.created_at)
    return [(i, d) for i, d in (await db.execute(stmt)).all()]


async def delivered_quantity(db: AsyncSession, order_id: uuid.UUID) -> Decimal:
    return await _sum(db, Cargo.quantity, Cargo.shipment_id == Shipment.id, Shipment.order_id == order_id, Shipment.status == "DELIVERED", Cargo.removed_at.is_(None))


async def payable(db: AsyncSession, order: Order) -> dict[str, Any]:
    """FR-093 / FR-108: accepted weight of final decisions at the agreed price. Pending weight counts zero."""
    decisions = await final_decisions(db, order.id)
    lines = {x.reservation_id: x for x in await agreement_service.current_lines(db, order.id)}
    of_lot = dict((await db.execute(select(Allocation.lot_id, Allocation.reservation_id).where(Allocation.reservation_id.in_(list(lines)), Allocation.lot_id.is_not(None), Allocation.released_at.is_(None)))).all())
    qty: dict[uuid.UUID, Decimal] = {}
    for i, d in decisions:
        qty[of_lot[i.lot_id]] = qty.get(of_lot[i.lot_id], ZERO) + d.accepted
    rows = [{"produce": f"{ln.snapshot['crop']['name_en']} {ln.snapshot['crop']['variety']}", "produce_km": ln.snapshot["crop"]["name_km"], "grade": ln.grade, "quantity": jsonable(q), "unit_price": jsonable(ln.unit_price),
             "amount": jsonable(line_total(q, ln.unit_price, order.currency))} for rid, q in qty.items() if (ln := lines[rid])]
    freight = await _sum(db, Shipment.fee, Shipment.order_id == order.id, Shipment.status == "DELIVERED")
    delivered = await delivered_quantity(db, order.id)
    return {
        "lines": rows, "accepted": sum(qty.values(), ZERO), "rejected": sum((d.rejected for _, d in decisions), ZERO), "pending": sum((d.pending for _, d in decisions), ZERO),
        "delivered": delivered, "uninspected": delivered - sum((i.presented for i, _ in decisions), ZERO),
        "merchandise": sum((Decimal(x["amount"]) for x in rows), ZERO), "freight": freight,
    }


async def fill_invoice(db: AsyncSession, v: Invoice, order: Order, freight: Optional[Decimal] = None) -> dict[str, Any]:
    """merchandise + freight + tax - deposit = due. The deposit is applied once (FR-112)."""
    p = await payable(db, order)
    v.lines, v.accepted_qty, v.merchandise = p["lines"], p["accepted"], p["merchandise"]
    v.freight = p["freight"] if freight is None else freight
    total = v.merchandise + v.freight + v.tax
    v.deposit = min(total, await unused_advance(db, order, v.adjusts_id or v.id))
    v.due = total - v.deposit
    return p


# ---------------------------------------------------------------- receipts
async def transfer_of(db: AsyncSession, provider: str, receiver: str, ref: str) -> Optional[Payment]:
    async with row_security.unrestricted(db):  # one bank transfer pays one order in the whole market (FR-107)
        return (await db.execute(select(Payment).where(Payment.provider == provider, Payment.receiver_ref == receiver, Payment.transfer_ref == ref))).scalar_one_or_none()


async def confirm_payment(a: Act, p: Payment, statement_ref: str, verifier: Optional[uuid.UUID]) -> str:
    """FR-106: exact match first, effect second. Late or odd money is kept in review and changes no trade state (FR-105)."""
    order = await a.lock(Order, p.order_id)
    p = await a.lock(Payment, p.id)
    if p.confirmed_at is not None:
        return p.result or ""
    intent = await a.lock(Intent, p.intent_id) if p.intent_id else None
    if intent is None or (p.amount, p.currency, p.receiver_ref) != (intent.amount, intent.currency, intent.receiver_ref):
        result = "MISMATCH"
    elif intent.status != "PENDING" or p.received_at > intent.expires_at or order.status == "CANCELLED":
        result = "REVIEW"
        if intent.status == "PENDING":
            intent.status = "EXPIRED"
            await a.audit("EXPIRE", intent)
        if intent.status == "EXPIRED":
            assert_transition(INTENT_TRANSITIONS, intent.status, "REVIEW", "Intent")
            intent.status = "REVIEW"
            await a.audit("REVIEW", intent, reason="Transfer arrived after expiry")
    else:
        result = "APPLIED"
        intent.status = "VERIFIED"
        await a.audit("VERIFY", intent)
    p.confirmed_at, p.verified_by, p.statement_ref, p.result = clock.now(), verifier, statement_ref, result
    await a.audit("CONFIRM", p, result=result, amount=p.amount, transfer_ref=p.transfer_ref)
    if result == "APPLIED" and intent is not None:
        await apply_payment(a, p, order)
        assert_transition(INTENT_TRANSITIONS, intent.status, "APPLIED", "Intent")
        intent.status = "APPLIED"
        await a.audit("APPLY", intent, amount=p.amount)
        await alerts.queue(a.db, await alerts.members(a.db, order.buyer_id, order.seller_id), kind="PAYMENT", title=f"{order.doc_no}: {jsonable(p.amount)} {p.currency} received", message=p.purpose.title(), href=f"/pay/payments?open={p.id}", entity=p, key=f"payment:{p.id}")
    else:
        await alerts.queue(a.db, await alerts.role_users(a.db, "FINANCE_OFFICER"), kind="PAYMENT", title=f"{order.doc_no}: transfer needs review", message=f"{result.title()}: {jsonable(p.amount)} {p.currency}, reference {p.transfer_ref}", href=f"/pay/payments?open={p.id}", entity=p, key=f"payment:{p.id}")
    await a.db.flush()
    return result


async def apply_payment(a: Act, p: Payment, order: Order) -> None:
    """The caller holds the order lock and has matched the receipt."""
    if p.purpose == "DEPOSIT":
        order.advance_received += p.amount
        await a.db.flush()
        g = await agreement_service.live_agreement(a.db, order.id, "SIGNED")
        if g is not None:
            await agreement_service.activate_if_ready(a, await a.lock(Agreement, g.id), order)
        return
    intent = await a.find(Intent, p.intent_id)
    v = await a.lock(Invoice, intent.invoice_id)
    v.paid += p.amount
    await settle_if_paid(a, v, order)


async def settle_if_paid(a: Act, v: Invoice, order: Order) -> bool:
    if v.status != "ISSUED" or v.paid < v.due:
        return False
    row: Optional[Invoice] = v
    while row is not None:
        assert_transition(INVOICE_TRANSITIONS, row.status, "SETTLED", "Invoice")
        row.status, row.settled_at = "SETTLED", clock.now()
        await a.audit("SETTLE", row)
        row = await a.lock(Invoice, row.adjusts_id) if row.adjusts_id else None
    assert_transition(ORDER_TRANSITIONS, order.status, "SETTLED", "Order")
    order.status = "SETTLED"
    await a.audit("SETTLE", order, invoice=v.doc_no)
    await agreement_service.finish(a, order)
    rest = await unused_advance(a.db, order)
    if rest > 0:  # WF-16 A1
        await request_refunds(a, order, rest, f"Deposit exceeds invoice {v.doc_no}")
    await alerts.queue(a.db, await alerts.members(a.db, order.buyer_id, order.seller_id), kind="ORDER", title=f"{order.doc_no} is settled", message="Complete the order to rate the trade.", href=f"/res/orders?open={order.id}", entity=order, key=f"settled:{order.id}")
    return True


# ---------------------------------------------------------------- intents
async def expire_if_due(a: Act, i: Intent) -> bool:
    """A recorded but unconfirmed receipt keeps the request open until finance has checked it."""
    if i.status != "PENDING" or i.expires_at > clock.now():
        return False
    if (await a.db.execute(select(Payment.id).where(Payment.intent_id == i.id, Payment.confirmed_at.is_(None)))).first():
        return False
    i.status = "EXPIRED"
    await a.audit("EXPIRE", i)
    return True


async def generate_intent(a: Act, order: Order, purpose: str, provider: str, receiver: str, expires_at: datetime) -> Intent:
    """FR-104: the exact approved amount, computed here and never taken from the client."""
    rows = (await a.db.execute(select(Intent).where(Intent.order_id == order.id, Intent.purpose == purpose).order_by(Intent.created_at.desc()).with_for_update())).scalars().all()
    for i in rows:
        if i.status == "PENDING" and i.expires_at > clock.now():
            return i
        if i.status == "PENDING":
            raise conflict("INTENT_UNRECONCILED", f"{i.doc_no} expired. Reconcile it before you request a new payment.", f"{i.doc_no} បានផុតកំណត់។ សូមផ្ទៀងផ្ទាត់វាមុនពេលស្នើសុំថ្មី។", {"intent": i.doc_no})
        if i.status == "REVIEW" and (await a.db.execute(select(Payment.id).where(Payment.intent_id == i.id, Payment.confirmed_at.is_not(None), Payment.resolved_at.is_(None)))).first():
            raise conflict("INTENT_UNRECONCILED", f"Finance is reviewing a late transfer for {i.doc_no}", f"ផ្នែកហិរញ្ញវត្ថុកំពុងពិនិត្យការផ្ទេរប្រាក់យឺតសម្រាប់ {i.doc_no}", {"intent": i.doc_no})
    invoice_id = None
    if purpose == "DEPOSIT":
        g = await agreement_service.live_agreement(a.db, order.id, "SIGNED")
        if g is None:
            raise conflict("AGREEMENT_REQUIRED", "Both parties must sign the agreement before the deposit", "ភាគីទាំងពីរត្រូវចុះហត្ថលេខាមុនពេលបង់ប្រាក់កក់")
        amount = agreement_service.deposit_missing(g, order)
    else:
        v = (await a.db.execute(select(Invoice).where(Invoice.order_id == order.id, Invoice.status == "ISSUED"))).scalars().first()
        if v is None:
            raise conflict("INVOICE_REQUIRED", "No issued invoice is waiting for payment", "មិនមានវិក្កយបត្រដែលត្រូវបង់ទេ")
        amount, invoice_id = v.due - v.paid, v.id
    if amount <= 0:
        raise conflict("NOTHING_DUE", "Nothing is due", "មិនមានប្រាក់ត្រូវបង់ទេ")
    no = await next_doc_no(a.db, "PAY")
    i = Intent(doc_no=no, status="PENDING", order_id=order.id, invoice_id=invoice_id, purpose=purpose, provider=provider, receiver_ref=receiver, amount=amount, currency=order.currency, expires_at=expires_at,
               external_ref=f"{no}-{uuid.uuid4().hex[:6].upper()}", created_by=a.cu.id)
    a.db.add(i)
    await a.audit("GENERATE", i, amount=amount, purpose=purpose)
    return i


async def partner_receipt(a: Act, source: str, payload: dict[str, Any], event_id: uuid.UUID) -> tuple[str, Optional[Payment]]:
    """FR-134: called only for authenticated events. Returns (event result, receipt)."""
    intent = (await a.db.execute(select(Intent).where(Intent.external_ref == str(payload.get("external_ref", ""))))).scalar_one_or_none()
    if intent is None:
        return "UNMATCHED", None
    await a.lock(Order, intent.order_id)
    amount, currency, receiver, ref = Decimal(str(payload["amount"])), payload["currency"], payload["receiver_ref"], payload["transfer_ref"]
    p = await transfer_of(a.db, intent.provider, receiver, ref)
    if p is not None:
        if (p.intent_id, p.amount, p.currency) != (intent.id, amount, currency):
            return "CONFLICT", p
        if p.confirmed_at is not None:
            return "DUPLICATE", p
    else:
        p = Payment(intent_id=intent.id, order_id=intent.order_id, purpose=intent.purpose, method="TRANSFER", amount=amount, currency=currency, transfer_ref=ref, receiver_ref=receiver, provider=intent.provider, received_at=clock.now(), created_by=None)
        a.db.add(p)
        await a.audit("RECEIVE", p, source=source)
    return await confirm_payment(a, p, f"event:{event_id}", None), p


__all__ = ["OrderLine"]
