"""Nightly ledger checks (SRS 10.3.1). Each difference is stored once with its source IDs until somebody reviews it."""
from decimal import Decimal
from typing import Any, Optional
import uuid

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.models.contract import Movement
from app.models.finance import Intent, Invoice, Payment, Refund
from app.models.harvest import Lot
from app.models.kf_base import ZERO
from app.models.oversight import ReconciliationException
from app.models.trade import Order
from app.services import alerts
from app.services.resource import jsonable

APPLIED = or_(Payment.result == "APPLIED", Payment.resolution == "APPLIED")


def _d(v: Any) -> Decimal:
    return Decimal(str(v or 0))


async def record(db: AsyncSession, kind: str, source_id: uuid.UUID, source_no: str, unit: str, expected: Decimal, actual: Decimal, detail: str) -> bool:
    """One open exception per source: the same difference is not reported again every night."""
    if (await db.execute(select(ReconciliationException.id).where(ReconciliationException.kind == kind, ReconciliationException.source_id == source_id, ReconciliationException.resolved_at.is_(None)))).first():
        return False
    db.add(ReconciliationException(kind=kind, source_id=source_id, source_no=source_no, unit=unit, expected=expected, actual=actual, detail=detail, found_at=clock.now()))
    await db.flush()
    return True


async def check_lots(db: AsyncSession) -> list[tuple[Any, ...]]:
    """Usable weight equals every movement, except what a buyer accepted or destroyed. No place may hold less than nothing."""
    left = and_(Movement.custody == "BUYER", Movement.reason.in_(("ACCEPTED", "DISPOSAL")))
    per_lot = select(Movement.lot_id, func.sum(case((left, 0), else_=Movement.delta)).label("q")).group_by(Movement.lot_id).subquery()
    total = func.coalesce(per_lot.c.q, 0)
    out = [("LOT", i, no, "kg", _d(q), _d(usable), "Signed movements and usable weight differ")
           for i, no, usable, q in (await db.execute(select(Lot.id, Lot.lot_code, Lot.usable, total).outerjoin(per_lot, per_lot.c.lot_id == Lot.id).where(func.abs(total - Lot.usable) > Decimal("0.0000005")))).all()]
    below = (select(Movement.lot_id, Movement.custody, func.sum(Movement.delta)).group_by(Movement.lot_id, Movement.custody).having(func.sum(Movement.delta) < Decimal("-0.0000005")))
    for lot_id, place, q in (await db.execute(below)).all():
        no = (await db.execute(select(Lot.lot_code).where(Lot.id == lot_id))).scalar_one()
        out.append(("LOT_PLACE", lot_id, no, "kg", ZERO, _d(q), f"Negative weight at {place}"))
    return out


async def check_money(db: AsyncSession) -> list[tuple[Any, ...]]:
    """Verified receipts against the amounts on orders and invoices, and refunds against their receipt."""
    out: list[tuple[Any, ...]] = []
    dep = select(Payment.order_id, func.sum(Payment.amount).label("q")).where(APPLIED, Payment.purpose == "DEPOSIT").group_by(Payment.order_id).subquery()
    got = func.coalesce(dep.c.q, 0)
    for i, no, cur, stored, q in (await db.execute(select(Order.id, Order.doc_no, Order.currency, Order.advance_received, got).outerjoin(dep, dep.c.order_id == Order.id).where(func.abs(got - Order.advance_received) > Decimal("0.00005")))).all():
        out.append(("ADVANCE", i, no, cur, _d(q), _d(stored), "Verified deposits and the advance on the order differ"))
    # An adjusted invoice takes over what was paid on the invoices before it, so an order is compared as a whole.
    bal = select(Payment.order_id, func.sum(Payment.amount).label("q")).join(Intent, Intent.id == Payment.intent_id).where(APPLIED, Payment.purpose == "BALANCE").group_by(Payment.order_id).subquery()
    replaced = select(Invoice.adjusts_id).where(Invoice.adjusts_id.is_not(None))
    inv = select(Invoice.order_id, func.sum(Invoice.paid).label("p")).where(Invoice.status != "DRAFT", Invoice.id.not_in(replaced)).group_by(Invoice.order_id).subquery()
    q_, p_ = func.coalesce(bal.c.q, 0), func.coalesce(inv.c.p, 0)
    stmt = select(Order.id, Order.doc_no, Order.currency, q_, p_).outerjoin(bal, bal.c.order_id == Order.id).outerjoin(inv, inv.c.order_id == Order.id).where(func.abs(q_ - p_) > Decimal("0.00005"))
    for i, no, cur, q, p in (await db.execute(stmt)).all():
        out.append(("BALANCE", i, no, cur, _d(q), _d(p), "Verified balance payments and the paid amount on the invoice differ"))
    back = select(Refund.payment_id, func.sum(Refund.amount).label("q")).where(Refund.status != "FAILED").group_by(Refund.payment_id).subquery()
    for i, ref, cur, amount, q in (await db.execute(select(Payment.id, Payment.transfer_ref, Payment.currency, Payment.amount, back.c.q).join(back, back.c.payment_id == Payment.id).where(back.c.q > Payment.amount))).all():
        out.append(("REFUND", i, ref, cur, _d(amount), _d(q), "Refunds exceed the receipt"))
    return out


async def run(db: AsyncSession) -> tuple[int, int]:
    """Returns (differences found, new ones). New ones are reported to finance and operations."""
    found = [*await check_lots(db), *await check_money(db)]
    fresh = [x for x in found if await record(db, *x)]
    if fresh:
        who = [*await alerts.role_users(db, "FINANCE_OFFICER"), *await alerts.role_users(db, "PLATFORM_ADMINISTRATOR"), *await alerts.role_users(db, "SUPER_ADMIN")]
        lines = [f"{no}: {jsonable(e)} / {jsonable(a)} {u}. {d}" for _, _, no, u, e, a, d in fresh[:5]]
        await alerts.queue(db, who, kind="RECONCILIATION", title=f"{len(fresh)} differences found in the nightly check", message="\n".join(lines), href="/gov/reconciliations", key=f"reconcile:{clock.today()}")
    return len(found), len(fresh)


def state_of(x: ReconciliationException) -> Optional[str]:
    return "RESOLVED" if x.resolved_at else "OPEN"
