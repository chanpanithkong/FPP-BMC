"""Certificates of farms, for the badges on harvest lots (SEC-13).

Revision ID: 0007_certifications
Revises: 0006_controls
"""
from alembic import op

from app.core.database import Base
import app.models  # noqa: F401
from app.models import row_security

revision = "0007_certifications"
down_revision = "0006_controls"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.tables["certifications"].create(bind=bind, checkfirst=True)
    row_security.install(bind)  # grants for the new table


def downgrade() -> None:
    op.drop_table("certifications")
