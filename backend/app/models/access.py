"""M01 Marketplace access (organizations, memberships, verifications) and platform support tables."""
import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Boolean, Date, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import UUIDMixin
from app.models.kf_base import DocMixin, MasterMixin, UTCDateTime, fk

ORG_KINDS = ("HOUSEHOLD_FARMER", "COOPERATIVE", "INDIVIDUAL", "BUSINESS_BUYER")
SELLER_KINDS = ("HOUSEHOLD_FARMER", "COOPERATIVE")
VERIFICATION_TRANSITIONS = {"DRAFT": ["SUBMITTED"], "SUBMITTED": ["APPROVED", "REJECTED"], "APPROVED": ["EXPIRED"]}


class Organization(Base, MasterMixin):
    __tablename__ = "organizations"

    kind: Mapped[str] = mapped_column(String(25), nullable=False, index=True)
    name_km: Mapped[str] = mapped_column(String(150), nullable=False)
    name_en: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    region: Mapped[str] = mapped_column(String(80), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    base_currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    # Set only by an approved verification (FR-008)
    verified_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    suspended_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    suspend_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Membership(Base, MasterMixin):
    __tablename__ = "memberships"

    user_id: Mapped[uuid.UUID] = fk("users")
    organization_id: Mapped[uuid.UUID] = fk("organizations")
    role_code: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    starts_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    ends_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)


class Verification(Base, DocMixin):
    __tablename__ = "verifications"

    organization_id: Mapped[uuid.UUID] = fk("organizations")
    evidence_ref: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    submitted_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    review_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    expires_on: Mapped[Optional[date]] = mapped_column(Date, nullable=True)


class IdempotencyRecord(Base, UUIDMixin):
    """SRS 15.1: caller + operation key is unique; the first result is replayed."""

    __tablename__ = "idempotency_records"
    __table_args__ = (UniqueConstraint("caller", "operation_key", name="uq_idempotency_caller_key"),)

    caller: Mapped[str] = mapped_column(String(80), nullable=False)
    operation_key: Mapped[str] = mapped_column(String(120), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status_code: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    response_body: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)


class AlertTask(Base, UUIDMixin):
    """Outbox for reminders and notices. M15 adds channels (Telegram) on top of this queue."""

    __tablename__ = "alert_tasks"

    user_id: Mapped[uuid.UUID] = fk("users", ondelete="CASCADE")
    kind: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    href: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    entity_type: Mapped[Optional[str]] = mapped_column(String(40), nullable=True, index=True)
    entity_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    watchlist_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True, index=True)
    optional: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, default=1, server_default="1", nullable=False)
    due_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(15), default="PENDING", nullable=False, index=True)
    sent_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    dedupe_key: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
