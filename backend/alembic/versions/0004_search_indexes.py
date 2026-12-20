"""Indexes for market search and for the newest-first lists (SRS NFR-02, NFR-09).

Revision ID: 0004_search_indexes
Revises: 0003_quoted_units
"""
from alembic import op

from app.core.database import Base
import app.models  # noqa: F401

revision = "0004_search_indexes"
down_revision = "0003_quoted_units"
branch_labels = None
depends_on = None


def _indexes():
    return [i for t in Base.metadata.sorted_tables for i in t.indexes if i.name.startswith("ix_listings_open_") or i.name in {f"ix_{t.name}_created_at" for t in app.models.NEWEST_FIRST}]


def upgrade() -> None:
    for i in _indexes():
        i.create(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    for i in _indexes():
        i.drop(bind=op.get_bind(), checkfirst=True)
