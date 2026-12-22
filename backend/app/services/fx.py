"""Approved exchange rates (LOC-06, Appendix J). A rate is never edited: a new row replaces it from its effective time."""
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.models.oversight import ExchangeRate
from app.services.resource import jsonable

PAIR = ("USD", "KHR")  # 1 USD costs `rate` KHR


async def latest_rate(db: AsyncSession) -> Optional[ExchangeRate]:
    """The newest rate that has started, also when it has expired."""
    stmt = select(ExchangeRate).where(ExchangeRate.base_currency == PAIR[0], ExchangeRate.quote_currency == PAIR[1], ExchangeRate.effective_at <= clock.now())
    return (await db.execute(stmt.order_by(ExchangeRate.effective_at.desc(), ExchangeRate.created_at.desc()).limit(1))).scalars().first()


async def current_rate(db: AsyncSession) -> Optional[ExchangeRate]:
    """The rate in force. An expired rate is never replaced by an older one: finance has to approve a new one."""
    r = await latest_rate(db)
    return None if r is None or (r.expires_at is not None and r.expires_at <= clock.now()) else r


def quote_of(r: Optional[ExchangeRate]) -> Optional[dict[str, Any]]:
    """What an agreement freezes, so both parties sign the source, direction and validity too."""
    return None if r is None else jsonable({"direction": f"{r.base_currency}/{r.quote_currency}", "rate": r.rate, "source": r.source, "effective_at": r.effective_at, "expires_at": r.expires_at})
