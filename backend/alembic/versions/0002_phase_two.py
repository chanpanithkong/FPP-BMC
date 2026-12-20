"""Trade completion (M09 to M16): new tables, and new columns on tables of an earlier installation.

Safe to run on a new database, where revision 0001 has already created everything.

Revision ID: 0002_phase_two
Revises: 0001_baseline
"""
from alembic import op
import sqlalchemy as sa

from app.core.database import Base
import app.models  # noqa: F401

revision = "0002_phase_two"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind, checkfirst=True)
    have = sa.inspect(bind)
    for table in Base.metadata.sorted_tables:
        known = {c["name"] for c in have.get_columns(table.name)}
        added = [c for c in table.columns if c.name not in known]
        for c in added:
            default = c.server_default.arg if c.server_default is not None else None
            if default is None and not c.nullable and c.default is not None and c.default.is_scalar:
                v = c.default.arg
                default = sa.text("true" if v is True else "false" if v is False else str(v)) if isinstance(v, (bool, int)) else str(v)
            # Existing rows have no value: a required column without a default stays nullable here.
            op.add_column(table.name, sa.Column(c.name, c.type, nullable=c.nullable or default is None, server_default=default))
        names = {c.name for c in added}
        indexes = {i["name"] for i in have.get_indexes(table.name)}
        for i in table.indexes:
            if i.name not in indexes and names & {c.name for c in i.columns}:
                i.create(bind=bind)


def downgrade() -> None:
    raise NotImplementedError("Restore the backup taken before the upgrade. Signed trade records are never dropped automatically.")
