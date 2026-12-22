"""Exchange rates, nightly differences, import records and PostgreSQL row-level security.

Revision ID: 0006_controls
Revises: 0005_listing_search_copy
"""
from alembic import op

from app.core.database import Base
import app.models  # noqa: F401
from app.models import row_security

revision = "0006_controls"
down_revision = "0005_listing_search_copy"
branch_labels = None
depends_on = None

TABLES = ("exchange_rates", "reconciliations", "import_records")


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind, tables=[Base.metadata.tables[t] for t in TABLES], checkfirst=True)
    row_security.install(bind)


def downgrade() -> None:
    row_security.uninstall(op.get_bind())
    for t in TABLES:
        op.drop_table(t)
