"""Keeps the unit a quantity or price was typed in (SRS LOC-05).

Revision ID: 0003_quoted_units
Revises: 0002_phase_two
"""
from alembic import op
import sqlalchemy as sa

from app.models.base import JSONType

revision = "0003_quoted_units"
down_revision = "0002_phase_two"
branch_labels = None
depends_on = None

TABLES = ("listings", "requests", "offers", "counters", "reservations", "forecasts")


def upgrade() -> None:
    have = sa.inspect(op.get_bind())
    for t in TABLES:
        if "quoted" not in {c["name"] for c in have.get_columns(t)}:
            op.add_column(t, sa.Column("quoted", JSONType, nullable=True))


def downgrade() -> None:
    for t in TABLES:
        op.drop_column(t, "quoted")
