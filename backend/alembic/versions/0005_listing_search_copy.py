"""Province and harvest window copied onto listings, with the indexes market search walks (SRS NFR-02).

Revision ID: 0005_listing_search_copy
Revises: 0004_search_indexes
"""
from alembic import op
import sqlalchemy as sa

from app.models.market import Listing
from app.models.search_copy import refresh

revision = "0005_listing_search_copy"
down_revision = "0004_search_indexes"
branch_labels = None
depends_on = None

COLUMNS = (("search_province", sa.String(80)), ("search_from", sa.Date()), ("search_to", sa.Date()))


def _indexes():
    return [i for i in Listing.__table__.indexes if i.name.startswith("ix_listings_search_")]


def upgrade() -> None:
    have = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("listings")}
    for name, kind in COLUMNS:
        if name not in have:
            op.add_column("listings", sa.Column(name, kind, nullable=True))
    op.execute(refresh())
    for i in _indexes():
        i.create(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    for i in _indexes():
        i.drop(bind=op.get_bind(), checkfirst=True)
    for name, _ in COLUMNS:
        op.drop_column("listings", name)
