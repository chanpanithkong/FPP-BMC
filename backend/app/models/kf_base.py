"""Column mixins for SRS Section 10.1 "standard columns"."""
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional
import uuid

from sqlalchemy import DateTime, Integer, Numeric, String, Uuid, event, inspect
from sqlalchemy.orm import Mapped, declared_attr, mapped_column
from sqlalchemy.types import TypeDecorator

from app.models.base import TimestampMixin, UUIDMixin

ZERO = Decimal("0")


class UTCDateTime(TypeDecorator):
    """Always returns aware UTC datetimes, also on SQLite (which drops the offset)."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    def process_result_value(self, value, dialect):
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


QTY = Numeric(18, 6)
MONEY = Numeric(18, 4)
RATE = Numeric(18, 8)


class MasterMixin(UUIDMixin, TimestampMixin):
    """Kind "master": optimistic locking through row_version (incremented on every UPDATE)."""

    updated_by: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)
    row_version: Mapped[int] = mapped_column(Integer, nullable=False)

    @declared_attr.directive
    def __mapper_args__(cls):
        return {"version_id_col": cls.row_version}


class DocMixin(MasterMixin):
    """Kind "doc": adds the business number and the Appendix H status."""

    doc_no: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(25), nullable=False, index=True)


class LedgerMixin(UUIDMixin, TimestampMixin):
    """Kind "ledger": an immutable event (SEC-27). Columns in `__stamps__` may be filled once, later; nothing else changes."""

    __stamps__: tuple[str, ...] = ()


@event.listens_for(LedgerMixin, "before_update", propagate=True)
def _ledger_is_append_only(mapper, connection, row) -> None:
    for attr in inspect(row).attrs:
        h = attr.history
        if attr.key == "updated_at" or not h.has_changes():
            continue
        if attr.key not in type(row).__stamps__ or (h.deleted and h.deleted[0] is not None):
            raise ValueError(f"{type(row).__name__}.{attr.key} is part of an immutable ledger")


@event.listens_for(LedgerMixin, "before_delete", propagate=True)
def _ledger_is_permanent(mapper, connection, row) -> None:
    raise ValueError(f"{type(row).__name__} is an immutable ledger")


def fk(target: str, nullable: bool = False, ondelete: str = "RESTRICT"):
    from sqlalchemy import ForeignKey

    return mapped_column(Uuid(as_uuid=True), ForeignKey(f"{target}.id", ondelete=ondelete), nullable=nullable, index=True)
