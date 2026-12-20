"""M07 Offers and competitive bidding; M08 Advance reservations and orders."""
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import Date, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import JSONType
from app.models.kf_base import MONEY, QTY, RATE, ZERO, DocMixin, MasterMixin, UTCDateTime, fk

OFFER_TRANSITIONS = {"DRAFT": ["SUBMITTED"], "SUBMITTED": ["ACCEPTED", "DECLINED", "EXPIRED"]}
AUCTION_TRANSITIONS = {"OPEN": ["CLOSED"], "CLOSED": ["AWARDED", "UNFILLED"]}
RESERVATION_TRANSITIONS = {"HELD": ["CONFIRMED", "EXPIRED", "RELEASED"], "CONFIRMED": ["CONVERTED", "RELEASED"]}
ORDER_TRANSITIONS = {
    "PLACED": ["CONFIRMED", "CANCELLED"],
    "CONFIRMED": ["ALLOCATED", "CANCELLED"],
    "ALLOCATED": ["DELIVERED"],
    "DELIVERED": ["SETTLED", "DISPUTED"],
    "DISPUTED": ["SETTLED"],
    "SETTLED": ["COMPLETED"],
}
# Orders whose quantity still counts as pool.committed
COMMITTED_ORDER_STATES = ("PLACED", "CONFIRMED", "ALLOCATED")


class Offer(Base, DocMixin):
    __tablename__ = "offers"

    listing_id: Mapped[uuid.UUID] = fk("listings")
    buyer_id: Mapped[uuid.UUID] = fk("organizations")
    request_id: Mapped[Optional[uuid.UUID]] = fk("requests", nullable=True)
    quantity: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    price: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    reservation_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True, index=True)
    quoted: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)  # LOC-05: value, unit and factor as typed


class Counter(Base, MasterMixin):
    """Immutable negotiation revisions. Revision 1 is the submitted offer itself (FR-054)."""

    __tablename__ = "counters"
    __table_args__ = (UniqueConstraint("offer_id", "revision", name="uq_counter_revision"),)

    offer_id: Mapped[uuid.UUID] = fk("offers")
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    proposer_id: Mapped[uuid.UUID] = fk("organizations")
    quantity: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    price: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    due_on: Mapped[date] = mapped_column(Date, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    quoted: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)  # LOC-05: value, unit and factor as typed


class Auction(Base, DocMixin):
    __tablename__ = "auctions"

    listing_id: Mapped[uuid.UUID] = fk("listings")
    opens_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    closes_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    minimum_rate: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    increment: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    tie_rule: Mapped[str] = mapped_column(String(40), nullable=False)
    # Confidential to the seller: below it the auction closes unfilled (FR-060).
    reserve_rate: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    winning_bid_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)
    reservation_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)


class Bid(Base, MasterMixin):
    __tablename__ = "bids"
    __table_args__ = (UniqueConstraint("auction_id", "sequence", name="uq_bid_sequence"),)

    auction_id: Mapped[uuid.UUID] = fk("auctions")
    buyer_id: Mapped[uuid.UUID] = fk("organizations")
    amount: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    quantity: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    sequence: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    rank: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)


class Reservation(Base, DocMixin):
    __tablename__ = "reservations"
    __table_args__ = (UniqueConstraint("buyer_id", "operation_key", name="uq_reservation_operation"),)

    listing_id: Mapped[uuid.UUID] = fk("listings")
    pool_id: Mapped[uuid.UUID] = fk("supply_pools")
    buyer_id: Mapped[uuid.UUID] = fk("organizations")
    seller_id: Mapped[uuid.UUID] = fk("organizations")
    quantity: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    operation_key: Mapped[str] = mapped_column(String(120), nullable=False)
    source_kind: Mapped[str] = mapped_column(String(15), nullable=False)  # LISTING | OFFER | BID
    source_ref: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    # Terms frozen when the claim is made (FR-063)
    unit_price: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    released_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True)
    quoted: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONType, nullable=True)  # LOC-05: value, unit and factor as typed


class Order(Base, DocMixin):
    __tablename__ = "orders"

    reservation_id: Mapped[uuid.UUID] = fk("reservations")
    buyer_id: Mapped[uuid.UUID] = fk("organizations")
    seller_id: Mapped[uuid.UUID] = fk("organizations")
    kind: Mapped[str] = mapped_column(String(15), nullable=False)  # FORWARD | READY | PERSONAL
    total: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    placed_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    agreement_ref: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    currency_rate: Mapped[Optional[Decimal]] = mapped_column(RATE, nullable=True)
    cancel_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cancel_evidence_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    # Written by M13 (deposits). A paid order cannot be cancelled until finance reviews the deposit (FR-064).
    advance_received: Mapped[Decimal] = mapped_column(MONEY, default=ZERO, nullable=False)
    deposit_reviewed_by: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)


class OrderLine(Base, MasterMixin):
    """Accepted terms. An amendment is a new row; the original purchase row is kept (FR-066)."""

    __tablename__ = "order_lines"
    __table_args__ = (UniqueConstraint("reservation_id", "revision", name="uq_order_line_revision"),)

    order_id: Mapped[uuid.UUID] = fk("orders", ondelete="CASCADE")
    reservation_id: Mapped[uuid.UUID] = fk("reservations")
    listing_id: Mapped[uuid.UUID] = fk("listings")
    qty: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    unit: Mapped[str] = mapped_column(String(10), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    amount: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    grade: Mapped[str] = mapped_column(String(20), nullable=False)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    state: Mapped[str] = mapped_column(String(15), default="CURRENT", nullable=False, index=True)
    prior_id: Mapped[Optional[uuid.UUID]] = fk("order_lines", nullable=True)
    proposed_by_org: Mapped[Optional[uuid.UUID]] = fk("organizations", nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Allocation(Base, MasterMixin):
    """One row per order line at confirmation (no lot yet); the seller assigns measured lots (FR-067)."""

    __tablename__ = "allocations"

    reservation_id: Mapped[uuid.UUID] = fk("reservations")
    order_line_id: Mapped[uuid.UUID] = fk("order_lines", ondelete="CASCADE")
    lot_id: Mapped[Optional[uuid.UUID]] = fk("lots", nullable=True)
    quantity: Mapped[Decimal] = mapped_column(QTY, nullable=False)
    committed_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    released_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime, nullable=True, index=True)
    operation_key: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
