"""Certification badges on harvest lots (SRS SEC-13)."""
from typing import Any, Sequence
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.models.farming import Certification, Season
from app.models.harvest import Lot


async def of_lots(db: AsyncSession, lots: Sequence[Lot]) -> dict[uuid.UUID, list[dict[str, Any]]]:
    """Approved, not expired today, and valid on the day the lot was picked. The end date always goes with the badge."""
    if not lots:
        return {}
    today = clock.today()
    rows = (await db.execute(
        select(Season.id, Certification).join(Certification, (Certification.farm_id == Season.farm_id) & (Certification.crop_id == Season.crop_id))
        .where(Season.id.in_({x.season_id for x in lots}), Certification.status == "APPROVED", Certification.valid_until >= today).order_by(Certification.scheme, Certification.valid_until.desc()))).all()
    out: dict[uuid.UUID, list[dict[str, Any]]] = {}
    for x in lots:
        shown: dict[str, dict[str, Any]] = {}
        for season_id, c in rows:
            if season_id == x.season_id and c.valid_from <= x.harvest_on <= c.valid_until:
                shown.setdefault(c.scheme, {"scheme": c.scheme, "issuer": c.issuer, "certificate_no": c.certificate_no, "valid_until": str(c.valid_until)})
        out[x.id] = list(shown.values())
    return out
