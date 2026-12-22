"""M02 Farms and cooperative mandates; M03 Crop seasons and field updates."""
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import Boolean, Date, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import JSONType
from app.models.kf_base import QTY, RATE, DocMixin, MasterMixin, UTCDateTime, fk

CERTIFICATION_TRANSITIONS = {"SUBMITTED": ["APPROVED", "REJECTED"], "APPROVED": ["REVOKED", "EXPIRED"]}
SEASON_TRANSITIONS = {"OPEN": ["HARVESTING"], "HARVESTING": ["CLOSED"]}
STAGES = ("PLANTED", "VEGETATIVE", "FLOWERING", "FRUITING", "MATURING", "HARVESTING")
MILESTONE_KINDS = ("FORECAST_REVIEW", "PICKING_READINESS", "FIELD_TASK")


class Farm(Base, MasterMixin):
    __tablename__ = "farms"
    __table_args__ = (UniqueConstraint("organization_id", "display_name", name="uq_farm_org_name"),)

    organization_id: Mapped[uuid.UUID] = fk("organizations")
    display_name: Mapped[str] = mapped_column(String(150), nullable=False)
    province: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(80), nullable=False)
    commune: Mapped[str] = mapped_column(String(80), nullable=False)
    public_area: Mapped[str] = mapped_column(String(200), nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    published_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)


class Plot(Base, MasterMixin):
    __tablename__ = "plots"
    __table_args__ = (UniqueConstraint("farm_id", "plot_code", name="uq_plot_farm_code"),)

    farm_id: Mapped[uuid.UUID] = fk("farms")
    plot_code: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    area_ha: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    land_ref: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Location(Base, MasterMixin):
    """Exact pickup point. Never part of a public projection (FR-010, FR-014)."""

    __tablename__ = "locations"

    farm_id: Mapped[uuid.UUID] = fk("farms")
    latitude: Mapped[Decimal] = mapped_column(RATE, nullable=False)
    longitude: Mapped[Decimal] = mapped_column(RATE, nullable=False)
    instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    permitted_from: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    consent_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)


class LocationShare(Base, MasterMixin):
    __tablename__ = "location_shares"
    __table_args__ = (UniqueConstraint("location_id", "organization_id", name="uq_location_share"),)

    location_id: Mapped[uuid.UUID] = fk("locations", ondelete="CASCADE")
    organization_id: Mapped[uuid.UUID] = fk("organizations")


class Mandate(Base, MasterMixin):
    __tablename__ = "mandates"

    farm_id: Mapped[uuid.UUID] = fk("farms")
    agent_id: Mapped[uuid.UUID] = fk("organizations")
    crop_scope: Mapped[list[str]] = mapped_column(JSONType, nullable=False)  # crop ids
    starts_on: Mapped[date] = mapped_column(Date, nullable=False)
    ends_on: Mapped[date] = mapped_column(Date, nullable=False)
    limits: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)  # {"max_quantity": "5000"}
    proposed_by_org: Mapped[uuid.UUID] = fk("organizations")
    approved_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    approved_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    revoke_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Crop(Base, MasterMixin):
    __tablename__ = "crops"
    __table_args__ = (UniqueConstraint("name_en", "variety", name="uq_crop_name_variety"),)

    name_km: Mapped[str] = mapped_column(String(120), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    variety: Mapped[str] = mapped_column(String(120), nullable=False)
    base_unit: Mapped[str] = mapped_column(String(10), default="kg", nullable=False)
    grade_scheme: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)  # {"A": "Export ..."}
    published_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    retired_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)


class Season(Base, DocMixin):
    __tablename__ = "seasons"

    plot_id: Mapped[uuid.UUID] = fk("plots")
    farm_id: Mapped[uuid.UUID] = fk("farms")
    crop_id: Mapped[uuid.UUID] = fk("crops")
    planted_on: Mapped[date] = mapped_column(Date, nullable=False)
    area_ha: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    owner_id: Mapped[uuid.UUID] = fk("users")


class Observation(Base, MasterMixin):
    """Ledger: rows are never updated; corrections append with prior_id (FR-022)."""

    __tablename__ = "observations"

    season_id: Mapped[uuid.UUID] = fk("seasons")
    stage: Mapped[str] = mapped_column(String(25), nullable=False)
    observed_on: Mapped[date] = mapped_column(Date, nullable=False)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    photo_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    actor_id: Mapped[uuid.UUID] = fk("users")
    prior_id: Mapped[Optional[uuid.UUID]] = fk("observations", nullable=True)


class Milestone(Base, MasterMixin):
    __tablename__ = "milestones"

    season_id: Mapped[uuid.UUID] = fk("seasons")
    kind: Mapped[str] = mapped_column(String(30), nullable=False)
    target_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    owner_id: Mapped[uuid.UUID] = fk("users")
    completed_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)


class Certification(Base, DocMixin):
    """SEC-13: a certificate of a farm for one crop. Lots picked inside its period show a badge after a reviewer approved the evidence."""

    __tablename__ = "certifications"

    farm_id: Mapped[uuid.UUID] = fk("farms")
    crop_id: Mapped[uuid.UUID] = fk("crops")
    scheme: Mapped[str] = mapped_column(String(80), nullable=False)
    certificate_no: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    issuer: Mapped[str] = mapped_column(String(150), nullable=False)
    valid_from: Mapped[date] = mapped_column(Date, nullable=False)
    valid_until: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    evidence_ref: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    submitted_by: Mapped[uuid.UUID] = fk("users")
    review_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
