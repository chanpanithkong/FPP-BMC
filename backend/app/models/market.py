"""M05 Produce listings and discovery; M06 Buyer demand and market prices."""
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import Boolean, Date, Index, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import JSONType
from app.models.kf_base import MONEY, QTY, RATE, ZERO, DocMixin, MasterMixin, UTCDateTime, fk

LISTING_TRANSITIONS = {"DRAFT": ["PUBLISHED"], "PUBLISHED": ["PAUSED", "CLOSED", "EXPIRED"], "PAUSED": ["PUBLISHED"]}
REQUEST_TRANSITIONS = {"DRAFT": ["PUBLISHED"], "PUBLISHED": ["CLOSED"]}
MODES = ("FORWARD", "READY")


class Listing(Base, DocMixin):
    __tablename__ = "listings"
    __table_args__ = tuple(
        Index(f"ix_listings_{name}", *cols, postgresql_where=text("status = 'PUBLISHED'"))
        for name, cols in {
            "open_rate": ("rate", "id"),
            "search_newest": (text("published_at DESC"), "id"),
            "search_from": ("search_from", "id"),
            "search_province_rate": ("search_province", "rate", "id"),
            "search_province_newest": ("search_province", text("published_at DESC"), "id"),
            "search_province_from": ("search_province", "search_from", "id"),
        }.items()
    )

    pool_id: Mapped[uuid.UUID] = fk("supply_pools")
    seller_id: Mapped[uuid.UUID] = fk("organizations")
    mandate_id: Mapped[Optional[uuid.UUID]] = fk("mandates", nullable=True)
    crop_id: Mapped[uuid.UUID] = fk("crops")
    headline: Mapped[str] = mapped_column(String(200), nullable=False)
    mode: Mapped[str] = mapped_column(String(15), nullable=False)
    minimum: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    step: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    rate: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    grade: Mapped[str] = mapped_column(String(20), nullable=False)
    terms: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)  # {"fulfillment": [...]}
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    published_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    quoted: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)  # LOC-05: value, unit and factor as typed
    # Copies for market search only, written by app/models/search_copy.py
    search_province: Mapped[Optional[str]] = mapped_column(String(80), nullable=True, info={"internal": True})
    search_from: Mapped[Optional[date]] = mapped_column(Date, nullable=True, info={"internal": True})
    search_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True, info={"internal": True})


class ListingMedia(Base, MasterMixin):
    __tablename__ = "listing_media"

    listing_id: Mapped[uuid.UUID] = fk("listings")
    object_ref: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    caption: Mapped[str] = mapped_column(String(200), nullable=False)
    taken_on: Mapped[date] = mapped_column(Date, nullable=False)
    visibility: Mapped[str] = mapped_column(String(15), default="PUBLIC", nullable=False)  # PUBLIC | REMOVED
    content_type: Mapped[str] = mapped_column(String(60), nullable=False)
    storage_backend: Mapped[str] = mapped_column(String(20), nullable=False)


class Search(Base, MasterMixin):
    __tablename__ = "searches"

    buyer_id: Mapped[Optional[uuid.UUID]] = fk("organizations", nullable=True)
    filters: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    sort_order: Mapped[str] = mapped_column(String(30), nullable=False)
    result_count: Mapped[int] = mapped_column(Integer, nullable=False)
    searched_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)


class Watchlist(Base, MasterMixin):
    __tablename__ = "watchlists"

    user_id: Mapped[uuid.UUID] = fk("users")
    crop_id: Mapped[uuid.UUID] = fk("crops")
    area: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)  # provinces, empty = anywhere
    earliest: Mapped[date] = mapped_column(Date, nullable=False)
    latest: Mapped[date] = mapped_column(Date, nullable=False)
    min_qty: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    max_price: Mapped[Optional[Decimal]] = mapped_column(MONEY, nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    subscribed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class BuyerRequest(Base, DocMixin):
    __tablename__ = "requests"

    buyer_id: Mapped[uuid.UUID] = fk("organizations")
    crop_id: Mapped[uuid.UUID] = fk("crops")
    grade: Mapped[str] = mapped_column(String(20), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    required_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    location: Mapped[str] = mapped_column(String(150), nullable=False)
    budget: Mapped[Optional[Decimal]] = mapped_column(MONEY, nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    filled_quantity: Mapped[Decimal] = mapped_column(QTY, default=ZERO, nullable=False)
    quoted: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)  # LOC-05: value, unit and factor as typed


class Match(Base, MasterMixin):
    __tablename__ = "matches"
    __table_args__ = (UniqueConstraint("request_id", "listing_id", name="uq_match_request_listing"),)

    request_id: Mapped[uuid.UUID] = fk("requests")
    listing_id: Mapped[uuid.UUID] = fk("listings")
    reasons: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    score: Mapped[Decimal] = mapped_column(RATE, nullable=False)
    matched_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    dismissed_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)


class PriceSample(Base, MasterMixin):
    __tablename__ = "price_samples"

    crop_id: Mapped[uuid.UUID] = fk("crops")
    area: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    market: Mapped[str] = mapped_column(String(120), nullable=False)
    grade: Mapped[str] = mapped_column(String(20), nullable=False)
    unit: Mapped[str] = mapped_column(String(20), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    amount: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    observed_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    source: Mapped[str] = mapped_column(String(150), nullable=False)
    review_state: Mapped[str] = mapped_column(String(15), default="DRAFT", nullable=False, index=True)
    verified_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    # Base units (kg) in one quoted unit, recorded by the reviewer. Empty = not comparable (FR-048).
    conversion_factor: Mapped[Optional[Decimal]] = mapped_column(QTY, nullable=True)
    review_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class PriceBulletin(Base, MasterMixin):
    __tablename__ = "price_bulletins"
    __table_args__ = (
        UniqueConstraint("crop_id", "area", "grade", "currency", "unit", "period_on", name="uq_bulletin_cell"),
    )

    crop_id: Mapped[uuid.UUID] = fk("crops")
    area: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    grade: Mapped[str] = mapped_column(String(20), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    unit: Mapped[str] = mapped_column(String(10), default="kg", nullable=False)
    period_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    median: Mapped[Optional[Decimal]] = mapped_column(MONEY, nullable=True)
    sample_count: Mapped[int] = mapped_column(Integer, nullable=False)
    published_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
