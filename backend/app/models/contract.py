"""M09 Farm purchase agreements and M10 Produce lots and traceability (lots live in harvest.py)."""
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
import uuid

from sqlalchemy import Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, JSONType
from app.models.kf_base import MONEY, QTY, RATE, DocMixin, LedgerMixin, MasterMixin, UTCDateTime, fk

AGREEMENT_TRANSITIONS = {"DRAFT": ["SUBMITTED"], "SUBMITTED": ["SIGNED"], "SIGNED": ["ACTIVE", "EXPIRED"], "ACTIVE": ["FULFILLED", "CANCELLED"]}
AMENDMENT_TRANSITIONS = {"DRAFT": ["SUBMITTED"], "SUBMITTED": ["APPROVED", "DECLINED"]}
LIVE_AGREEMENT_STATES = ("DRAFT", "SUBMITTED", "SIGNED", "ACTIVE")


class Agreement(Base, DocMixin):
    __tablename__ = "agreements"

    order_id: Mapped[uuid.UUID] = fk("orders")
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    terms: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    digest: Mapped[str] = mapped_column(String(64), nullable=False)
    deposit_rate: Mapped[Decimal] = mapped_column(RATE, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    expected_value: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    deposit_amount: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    effective_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    # Cancellation review of an active agreement: one party asks, the other confirms (FR-073)
    cancel_requested_by: Mapped[Optional[uuid.UUID]] = fk("organizations", nullable=True)
    cancel_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cancel_refund: Mapped[Optional[Decimal]] = mapped_column(MONEY, nullable=True)
    cancel_evidence_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)


class Acceptance(Base, LedgerMixin):
    __tablename__ = "acceptances"
    __stamps__ = ("withdrawn_at", "withdraw_reason")

    agreement_id: Mapped[uuid.UUID] = fk("agreements")
    actor_id: Mapped[uuid.UUID] = fk("users")
    party_id: Mapped[uuid.UUID] = fk("organizations")
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    digest: Mapped[str] = mapped_column(String(64), nullable=False)
    method: Mapped[str] = mapped_column(String(20), nullable=False)  # IN_APP | PAPER
    language: Mapped[str] = mapped_column(String(5), nullable=False)
    accepted_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    evidence_ref: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    signature_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    withdrawn_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    withdraw_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Amendment(Base, DocMixin):
    __tablename__ = "amendments"

    agreement_id: Mapped[uuid.UUID] = fk("agreements")
    prior_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    new_terms: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    effects: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    proposed_by_org: Mapped[uuid.UUID] = fk("organizations")
    proposed_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    decision_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    decision_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Schedule(Base, MasterMixin):
    """One installment of an agreement. Installments together never exceed the approved quantity (FR-077)."""

    __tablename__ = "schedules"

    agreement_id: Mapped[uuid.UUID] = fk("agreements")
    window_start: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    window_end: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
    qty: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    destination: Mapped[str] = mapped_column(String(200), nullable=False)
    grade: Mapped[str] = mapped_column(String(20), nullable=False)
    state: Mapped[str] = mapped_column(String(15), default="DRAFT", nullable=False, index=True)  # DRAFT | SCHEDULED | DELIVERED | CANCELLED
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


# ---------------------------------------------------------------- M10 ledgers
class Weighing(Base, LedgerMixin):
    """A scale reading in kg. A correction is a new reading that points to the one it replaces (FR-082)."""

    __tablename__ = "weighings"
    __table_args__ = (UniqueConstraint("supersedes_id", name="uq_weighing_supersedes"),)

    lot_id: Mapped[uuid.UUID] = fk("lots")
    gross: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    tare: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    net: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    unit: Mapped[str] = mapped_column(String(10), default="kg", nullable=False)
    entered_unit: Mapped[str] = mapped_column(String(10), default="kg", nullable=False)
    device_ref: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    measured_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(10), nullable=False)  # STOCK | CHECK
    actor_id: Mapped[uuid.UUID] = fk("users")
    supersedes_id: Mapped[Optional[uuid.UUID]] = fk("weighings", nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Movement(Base, LedgerMixin):
    """Signed physical quantity per lot and custody place. The same event key never posts twice (FR-084)."""

    __tablename__ = "movements"
    __table_args__ = (UniqueConstraint("reversal_id", name="uq_movement_reversal"),)

    lot_id: Mapped[uuid.UUID] = fk("lots")
    delta: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    reason: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    custody: Mapped[str] = mapped_column(String(10), nullable=False, index=True)  # FARM | TRANSIT | BUYER
    location: Mapped[str] = mapped_column(String(200), nullable=False)
    event_key: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    at_time: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reversal_id: Mapped[Optional[uuid.UUID]] = fk("movements", nullable=True)


class LotLink(Base, MasterMixin):
    """Parent and child of a split. The child lot is the tagged package or consignment (FR-085)."""

    __tablename__ = "lot_links"

    parent_id: Mapped[uuid.UUID] = fk("lots")
    child_id: Mapped[uuid.UUID] = fk("lots")
    quantity: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    event_ref: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(10), default="DRAFT", nullable=False, index=True)  # DRAFT | POSTED
