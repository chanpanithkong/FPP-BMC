"""M04 Harvest forecasting and capacity, plus the M10 `lots` table that order allocations need."""
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import Boolean, Date, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import JSONType
from app.models.kf_base import QTY, RATE, ZERO, DocMixin, MasterMixin, UTCDateTime, fk

FORECAST_TRANSITIONS = {"DRAFT": ["PUBLISHED"], "PUBLISHED": ["SUPERSEDED", "WITHDRAWN"]}
SHORTFALL_TRANSITIONS = {"OPEN": ["PROPOSED"], "PROPOSED": ["RESOLVED", "DISPUTED"], "DISPUTED": ["RESOLVED"]}


class Forecast(Base, DocMixin):
    __tablename__ = "forecasts"
    __table_args__ = (UniqueConstraint("season_id", "revision", name="uq_forecast_revision"),)

    season_id: Mapped[uuid.UUID] = fk("seasons")
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    start_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    end_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    estimate: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    reserve_rate: Mapped[Decimal] = mapped_column(RATE, nullable=False)
    source: Mapped[str] = mapped_column(String(80), nullable=False)
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    prior_id: Mapped[Optional[uuid.UUID]] = fk("forecasts", nullable=True)
    method_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    quoted: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)  # LOC-05: value, unit and factor as typed


class SupplyPool(Base, MasterMixin):
    """One shared ceiling per season. Every sales channel claims from this row (FR-027, FR-061)."""

    __tablename__ = "supply_pools"
    __table_args__ = (UniqueConstraint("season_id", name="uq_pool_season"),)

    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    season_id: Mapped[uuid.UUID] = fk("seasons")
    forecast_id: Mapped[uuid.UUID] = fk("forecasts")
    phase: Mapped[str] = mapped_column(String(15), default="FORECAST", nullable=False)  # FORECAST | FINAL
    cap: Mapped[Decimal] = mapped_column(QTY, default=ZERO, nullable=False)
    held: Mapped[Decimal] = mapped_column(QTY, default=ZERO, nullable=False)
    committed: Mapped[Decimal] = mapped_column(QTY, default=ZERO, nullable=False)
    consumed: Mapped[Decimal] = mapped_column(QTY, default=ZERO, nullable=False)
    blocked: Mapped[Decimal] = mapped_column(QTY, default=ZERO, nullable=False)
    seq: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    frozen: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    freeze_reason: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    @property
    def available(self) -> Decimal:
        """SRS 8.2: max(0, ceiling - held - committed - consumed - blocked)."""
        return max(ZERO, self.cap - self.held - self.committed - self.consumed - self.blocked)

    @property
    def at_risk(self) -> Decimal:
        """Promised quantity that the ceiling no longer covers."""
        return max(ZERO, self.committed + self.consumed + self.blocked - self.cap)


class Shortfall(Base, DocMixin):
    __tablename__ = "shortfalls"

    pool_id: Mapped[uuid.UUID] = fk("supply_pools")
    # The commitment at risk. M09 fills agreement_id once signed agreements exist.
    order_id: Mapped[uuid.UUID] = fk("orders")
    agreement_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True, index=True)
    deficit: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    proposal: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    decision: Mapped[Optional[str]] = mapped_column(String(25), nullable=True)
    due_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    resolution_ref: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)


class Readiness(Base, MasterMixin):
    __tablename__ = "readiness"

    forecast_id: Mapped[uuid.UUID] = fk("forecasts")
    evidence_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    available_on: Mapped[date] = mapped_column(Date, nullable=False)
    # Empty until the farmer acts: reaching the date never confirms by itself (FR-031).
    confirmed_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    withdrawn_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    withdraw_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Lot(Base, MasterMixin):
    __tablename__ = "lots"

    season_id: Mapped[uuid.UUID] = fk("seasons")
    pool_id: Mapped[uuid.UUID] = fk("supply_pools")
    harvest_on: Mapped[date] = mapped_column(Date, nullable=False)
    grade: Mapped[str] = mapped_column(String(20), nullable=False)
    lot_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    gross: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    tare: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    measured: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    usable: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    location: Mapped[str] = mapped_column(String(150), nullable=False)
    state: Mapped[str] = mapped_column(String(20), default="REGISTERED", nullable=False, index=True)
