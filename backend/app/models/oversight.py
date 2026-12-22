"""M14 Reputation and case management, M15 Alerts and Telegram, M16 Governance, reporting and integrations."""
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
import uuid

from sqlalchemy import Boolean, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, JSONType
from app.models.kf_base import QTY, RATE, DocMixin, LedgerMixin, MasterMixin, UTCDateTime, fk

COMPLAINT_TRANSITIONS = {"OPEN": ["REVIEWING"], "REVIEWING": ["CLOSED"]}
APPEAL_TRANSITIONS = {"DRAFT": ["SUBMITTED"], "SUBMITTED": ["DECIDED"]}


# ---------------------------------------------------------------- M14
class Review(Base, MasterMixin):
    __tablename__ = "reviews"
    __table_args__ = (UniqueConstraint("order_id", "author_org_id", name="uq_review_order_author"),)

    order_id: Mapped[uuid.UUID] = fk("orders")
    author_id: Mapped[uuid.UUID] = fk("users")
    author_org_id: Mapped[uuid.UUID] = fk("organizations")
    target_id: Mapped[uuid.UUID] = fk("organizations")
    stars: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    moderation_state: Mapped[str] = mapped_column(String(10), default="DRAFT", nullable=False, index=True)  # DRAFT | VISIBLE | HIDDEN
    moderated_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    moderation_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Score(Base, MasterMixin):
    """average is NULL, never zero, while there are no eligible reviews (FR-116)."""

    __tablename__ = "scores"
    __table_args__ = (UniqueConstraint("organization_id", name="uq_score_organization"),)

    organization_id: Mapped[uuid.UUID] = fk("organizations")
    eligible_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sum_points: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    average: Mapped[Optional[Decimal]] = mapped_column(RATE, nullable=True)
    cutoff: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)


class Complaint(Base, DocMixin):
    __tablename__ = "complaints"

    reporter_id: Mapped[uuid.UUID] = fk("users")
    reporter_org_id: Mapped[Optional[uuid.UUID]] = fk("organizations", nullable=True)
    target_ref: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    target_org_id: Mapped[uuid.UUID] = fk("organizations")
    category: Mapped[str] = mapped_column(String(25), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    owner_id: Mapped[uuid.UUID] = fk("users")
    action: Mapped[Optional[str]] = mapped_column(String(15), nullable=True)  # NONE | WARNING | SUSPEND
    outcome: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    closed_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)


class Appeal(Base, DocMixin):
    __tablename__ = "appeals"

    complaint_id: Mapped[uuid.UUID] = fk("complaints")
    requester_id: Mapped[uuid.UUID] = fk("users")
    requester_org_id: Mapped[uuid.UUID] = fk("organizations")
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    reviewer_id: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    decision: Mapped[Optional[str]] = mapped_column(String(12), nullable=True)  # UPHELD | OVERTURNED
    outcome: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    decided_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)


# ---------------------------------------------------------------- M15 (notifications extend the platform table)
class Subscription(Base, MasterMixin):
    __tablename__ = "subscriptions"

    user_id: Mapped[uuid.UUID] = fk("users")
    channel: Mapped[str] = mapped_column(String(10), nullable=False)  # IN_APP | TELEGRAM
    destination_ref: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    locale: Mapped[str] = mapped_column(String(5), default="km", nullable=False)
    consent_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    disabled_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    disabled_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)


class Delivery(Base, MasterMixin):
    __tablename__ = "deliveries"
    __table_args__ = (UniqueConstraint("notification_id", "subscription_id", name="uq_delivery_channel"),)

    notification_id: Mapped[uuid.UUID] = fk("notifications", ondelete="CASCADE")
    subscription_id: Mapped[uuid.UUID] = fk("subscriptions")
    channel: Mapped[str] = mapped_column(String(10), nullable=False)
    optional: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    next_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    provider_ref: Mapped[Optional[str]] = mapped_column(String(80), nullable=True, index=True)
    outcome: Mapped[str] = mapped_column(String(12), default="PENDING", nullable=False, index=True)  # PENDING | RETRY | SENT | FAILED | SUPPRESSED
    error: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)


class ChatLink(Base, MasterMixin):
    """Short-lived action link for one participant. Only the hash of the token is stored (FR-127)."""

    __tablename__ = "chat_links"

    order_id: Mapped[uuid.UUID] = fk("orders")
    user_id: Mapped[uuid.UUID] = fk("users")
    organization_id: Mapped[uuid.UUID] = fk("organizations")
    purpose: Mapped[str] = mapped_column(String(15), nullable=False)  # VIEW_TERMS | ACCEPT_TERMS
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    issued_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    used_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)


# ---------------------------------------------------------------- M16 (audits are the platform audit log)
class Report(Base, MasterMixin):
    """A saved run. Exports are made from the stored rows, so totals always match (FR-136)."""

    __tablename__ = "reports"

    owner_id: Mapped[uuid.UUID] = fk("users")
    organization_id: Mapped[Optional[uuid.UUID]] = fk("organizations", nullable=True)
    report_code: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    filters: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    cutoff: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
    columns: Mapped[list[Any]] = mapped_column(JSONType, nullable=False)
    rows: Mapped[list[Any]] = mapped_column(JSONType, nullable=False)
    totals: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    output_ref: Mapped[Optional[str]] = mapped_column(String(80), nullable=True, index=True)


class PartnerEvent(Base, LedgerMixin):
    __tablename__ = "events"
    __stamps__ = ("replayed_at", "replay_result")
    __table_args__ = (UniqueConstraint("source", "event_ref", "digest", name="uq_event_payload"),)

    source: Mapped[str] = mapped_column(String(30), nullable=False)
    event_ref: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    digest: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    received_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    result: Mapped[str] = mapped_column(String(12), nullable=False, index=True)  # APPLIED | REVIEW | MISMATCH | UNMATCHED | DUPLICATE | CONFLICT | UNVERIFIED
    transaction_ref: Mapped[Optional[str]] = mapped_column(String(80), nullable=True, index=True)
    replayed_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    replay_result: Mapped[Optional[str]] = mapped_column(String(12), nullable=True)


class Export(Base, MasterMixin):
    __tablename__ = "exports"

    report_id: Mapped[uuid.UUID] = fk("reports")
    format: Mapped[str] = mapped_column(String(5), nullable=False)  # CSV | PDF | XLSX
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    artifact_ref: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    storage_backend: Mapped[str] = mapped_column(String(20), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    revoke_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    requested_by: Mapped[uuid.UUID] = fk("users")


class ExchangeRate(Base, LedgerMixin):
    """LOC-06: an approved rate with its source, direction and period. 1 base_currency = rate quote_currency."""

    __tablename__ = "exchange_rates"

    base_currency: Mapped[str] = mapped_column(String(3), nullable=False)
    quote_currency: Mapped[str] = mapped_column(String(3), nullable=False)
    rate: Mapped[Decimal] = mapped_column(RATE, nullable=False)
    source: Mapped[str] = mapped_column(String(200), nullable=False)
    effective_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    approved_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    prior_rate: Mapped[Optional[Decimal]] = mapped_column(RATE, nullable=True)


class ReconciliationException(Base, LedgerMixin):
    """SRS 10.3.1: a difference found by the nightly check. Only the review may be added later."""

    __tablename__ = "reconciliations"
    __stamps__ = ("resolved_at", "resolved_by", "resolution")

    kind: Mapped[str] = mapped_column(String(15), nullable=False, index=True)  # POOL | LOT | LOT_PLACE | ADVANCE | BALANCE | REFUND
    source_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    source_no: Mapped[str] = mapped_column(String(120), nullable=False)
    unit: Mapped[str] = mapped_column(String(3), nullable=False)
    expected: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    actual: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    detail: Mapped[str] = mapped_column(String(255), nullable=False)
    found_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    resolved_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    resolution: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class ImportRecord(Base, LedgerMixin):
    """Appendix L: which source row became which record, so an import can be run again safely."""

    __tablename__ = "import_records"
    __table_args__ = (UniqueConstraint("source_system", "entity", "source_id", name="uq_import_source"),)

    source_system: Mapped[str] = mapped_column(String(60), nullable=False)
    entity: Mapped[str] = mapped_column(String(20), nullable=False)
    source_id: Mapped[str] = mapped_column(String(120), nullable=False)
    target_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    digest: Mapped[str] = mapped_column(String(64), nullable=False)


__all__ = ["LedgerMixin"]
