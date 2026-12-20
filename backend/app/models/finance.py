"""M13 Deposits and final settlement."""
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
import uuid

from sqlalchemy import Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, JSONType
from app.models.kf_base import MONEY, QTY, ZERO, DocMixin, LedgerMixin, UTCDateTime, fk

INTENT_TRANSITIONS = {"PENDING": ["VERIFIED", "EXPIRED", "FAILED"], "VERIFIED": ["APPLIED"], "EXPIRED": ["REVIEW"]}
INVOICE_TRANSITIONS = {"DRAFT": ["ISSUED"], "ISSUED": ["SETTLED", "ADJUSTED"], "ADJUSTED": ["SETTLED"]}
REFUND_TRANSITIONS = {"REQUESTED": ["APPROVED"], "APPROVED": ["SUBMITTED"], "SUBMITTED": ["PAID", "UNCERTAIN"], "UNCERTAIN": ["PAID", "FAILED"]}


class Intent(Base, DocMixin):
    """One exact payment request: deposit or balance (FR-104)."""

    __tablename__ = "intents"

    order_id: Mapped[uuid.UUID] = fk("orders")
    invoice_id: Mapped[Optional[uuid.UUID]] = fk("invoices", nullable=True)
    purpose: Mapped[str] = mapped_column(String(10), nullable=False)  # DEPOSIT | BALANCE
    provider: Mapped[str] = mapped_column(String(20), nullable=False)  # KHQR | CASH
    receiver_ref: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    amount: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    external_ref: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)


class Payment(Base, LedgerMixin):
    """A receipt. It has no effect until it is confirmed, and it is applied once (FR-106, FR-107)."""

    __tablename__ = "payments"
    __stamps__ = ("confirmed_at", "verified_by", "result", "statement_ref", "resolved_at", "resolution")
    __table_args__ = (UniqueConstraint("provider", "receiver_ref", "transfer_ref", name="uq_payment_transfer"),)

    intent_id: Mapped[Optional[uuid.UUID]] = fk("intents", nullable=True)
    order_id: Mapped[uuid.UUID] = fk("orders")
    purpose: Mapped[str] = mapped_column(String(10), nullable=False)
    method: Mapped[str] = mapped_column(String(10), nullable=False)  # CASH | TRANSFER
    amount: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    transfer_ref: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    receiver_ref: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(20), nullable=False)
    evidence_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    actor_id: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    received_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    verified_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    statement_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    result: Mapped[Optional[str]] = mapped_column(String(12), nullable=True, index=True)  # APPLIED | REVIEW | MISMATCH
    resolved_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    resolution: Mapped[Optional[str]] = mapped_column(String(12), nullable=True)  # APPLIED | REFUND


class Invoice(Base, DocMixin):
    __tablename__ = "invoices"

    order_id: Mapped[uuid.UUID] = fk("orders")
    accepted_qty: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    merchandise: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    freight: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    tax: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    deposit: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    due: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    paid: Mapped[Decimal] = mapped_column(MONEY, default=ZERO, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    lines: Mapped[list[Any]] = mapped_column(JSONType, default=list, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    issued_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    settled_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    adjusts_id: Mapped[Optional[uuid.UUID]] = fk("invoices", nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Refund(Base, DocMixin):
    __tablename__ = "refunds"
    __table_args__ = (UniqueConstraint("payout_ref", name="uq_refund_payout"),)

    payment_id: Mapped[uuid.UUID] = fk("payments")
    order_id: Mapped[uuid.UUID] = fk("orders")
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    requested_by: Mapped[uuid.UUID] = fk("users")
    approved_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    payout_ref: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    paid_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
