"""M11 Grading and quantity acceptance, M12 Collection and delivery."""
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
import uuid

from sqlalchemy import Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, JSONType
from app.models.kf_base import MONEY, QTY, DocMixin, LedgerMixin, MasterMixin, UTCDateTime, fk

INSPECTION_TRANSITIONS = {"OPEN": ["SUBMITTED"], "SUBMITTED": ["FINALIZED"]}
DISPUTE_TRANSITIONS = {"OPEN": ["REVIEWING"], "REVIEWING": ["RESOLVED"]}
SHIPMENT_TRANSITIONS = {"PLANNED": ["DISPATCHED"], "DISPATCHED": ["DELIVERED", "FAILED"], "FAILED": ["DISPATCHED", "RETURNED"]}


class Inspection(Base, DocMixin):
    __tablename__ = "inspections"
    __table_args__ = (UniqueConstraint("order_id", "lot_id", "attempt", name="uq_inspection_attempt"),)

    lot_id: Mapped[uuid.UUID] = fk("lots")
    order_id: Mapped[uuid.UUID] = fk("orders")
    attempt: Mapped[int] = mapped_column(Integer, default=1, nullable=False)  # one per arrival of the lot
    inspector_id: Mapped[uuid.UUID] = fk("users")
    scheme_rev: Mapped[str] = mapped_column(String(80), nullable=False)
    # Agreed criteria and presented net weight, frozen when the inspection opens (FR-088)
    criteria: Mapped[list[Any]] = mapped_column(JSONType, nullable=False)
    presented: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    inspected_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    evidence_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)


class Finding(Base, MasterMixin):
    __tablename__ = "findings"

    inspection_id: Mapped[uuid.UUID] = fk("inspections")
    criterion: Mapped[str] = mapped_column(String(60), nullable=False)
    observed: Mapped[str] = mapped_column(String(255), nullable=False)
    unit: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    photo_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    outcome: Mapped[str] = mapped_column(String(10), nullable=False)  # PASS | FAIL
    state: Mapped[str] = mapped_column(String(12), default="CURRENT", nullable=False, index=True)  # CURRENT | SUPERSEDED
    supersedes_id: Mapped[Optional[uuid.UUID]] = fk("findings", nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Decision(Base, MasterMixin):
    """accepted + rejected + pending = presented net, always (FR-092). Only accepted weight is payable (FR-093)."""

    __tablename__ = "decisions"
    __table_args__ = (UniqueConstraint("inspection_id", "revision", name="uq_decision_revision"),)

    inspection_id: Mapped[uuid.UUID] = fk("inspections")
    accepted: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    rejected: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    pending: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    decided_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    state: Mapped[str] = mapped_column(String(12), default="DRAFT", nullable=False, index=True)  # DRAFT | SUBMITTED | FINAL | SUPERSEDED
    submitted_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    disposition: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)  # RETURN | DISPOSE
    disposition_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)


class Dispute(Base, DocMixin):
    __tablename__ = "disputes"

    decision_id: Mapped[uuid.UUID] = fk("decisions")
    order_id: Mapped[uuid.UUID] = fk("orders")
    opened_by: Mapped[uuid.UUID] = fk("users")
    evidence: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    owner_id: Mapped[uuid.UUID] = fk("users")
    quantity: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    hold_amount: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    remedy: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)  # ACCEPT | RETURN | DISPOSE
    resolution: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resolution_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)


# ---------------------------------------------------------------- M12
class Shipment(Base, DocMixin):
    __tablename__ = "shipments"

    order_id: Mapped[uuid.UUID] = fk("orders")
    schedule_id: Mapped[Optional[uuid.UUID]] = fk("schedules", nullable=True)
    mode: Mapped[str] = mapped_column(String(10), nullable=False)  # PICKUP | FARMER | CARRIER
    origin_ref: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    destination_ref: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    carrier_id: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    fee: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    fee_approved_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    collect_from: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    collect_to: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    attempt: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    dispatched_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    delivered_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    operation_key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)


class Cargo(Base, MasterMixin):
    __tablename__ = "cargo"

    shipment_id: Mapped[uuid.UUID] = fk("shipments")
    lot_id: Mapped[uuid.UUID] = fk("lots")
    quantity: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    package_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    seal_ref: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    removed_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)


class Handoff(Base, LedgerMixin):
    """Custody passes only when the next holder confirms (FR-100)."""

    __tablename__ = "handoffs"
    __stamps__ = ("confirmed_at", "confirmed_by")

    shipment_id: Mapped[uuid.UUID] = fk("shipments")
    actor_id: Mapped[uuid.UUID] = fk("users")
    previous_holder: Mapped[str] = mapped_column(String(200), nullable=False)
    next_holder: Mapped[str] = mapped_column(String(200), nullable=False)
    next_org_id: Mapped[Optional[uuid.UUID]] = fk("organizations", nullable=True)
    next_user_id: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    kind: Mapped[str] = mapped_column(String(10), nullable=False)  # LOADING | TRANSFER | ARRIVAL | RETURN
    at_time: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
    event_key: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    confirmed_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)


class Proof(Base, LedgerMixin):
    __tablename__ = "proofs"
    __stamps__ = ("verified_at", "verified_by", "verification")

    shipment_id: Mapped[uuid.UUID] = fk("shipments")
    attempt: Mapped[int] = mapped_column(Integer, nullable=False)
    recipient_ref: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    proof_ref: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    result: Mapped[str] = mapped_column(String(10), nullable=False)  # DELIVERED | FAILED | RETURNED
    captured_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    actor_id: Mapped[uuid.UUID] = fk("users")
    verified_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    verified_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    verification: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # BUYER_MEMBER | RELEASE_CODE
