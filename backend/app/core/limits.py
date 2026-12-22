"""Request limits (SRS 12.3 and 18: 429 RATE_LIMITED with Retry-After).

The counters live in Redis, so all web processes share them. While Redis is away each process counts for itself: a limit may
then let more through, but nobody is locked out and no trade depends on Redis.
"""
import logging
import time
from typing import Any, Optional

from app.core.config import get_settings
from app.core.exceptions import AppException

logger = logging.getLogger("app.limits")
RETRY_REDIS_AFTER = 30.0
_HIT = "local n = redis.call('INCR', KEYS[1]) if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end return {n, redis.call('TTL', KEYS[1])}"

_client: Any = None
_away_until = 0.0
_local: dict[str, tuple[int, float]] = {}


def _count_here(key: str, window: int) -> tuple[int, int]:
    now = time.monotonic()
    if len(_local) > 10_000:
        for k in [k for k, (_, end) in _local.items() if end <= now]:
            del _local[k]
    n, end = _local.get(key, (0, 0.0))
    if end <= now:
        n, end = 0, now + window
    _local[key] = (n + 1, end)
    return n + 1, max(1, round(end - now))


async def _count(key: str, window: int) -> tuple[int, int]:
    global _client, _away_until
    url = get_settings().REDIS_URL
    if url and time.monotonic() >= _away_until:
        try:
            if _client is None:
                import redis.asyncio as aioredis

                _client = aioredis.from_url(url, socket_connect_timeout=0.5, socket_timeout=0.5)
            n, ttl = await _client.eval(_HIT, 1, f"kampufarm:limit:{key}", window)
            return int(n), max(1, int(ttl))
        except Exception as exc:
            _away_until = time.monotonic() + RETRY_REDIS_AFTER
            logger.warning("Redis is away (%s). Limits are counted per process for %s s", exc, int(RETRY_REDIS_AFTER))
    return _count_here(key, window)


async def limit(key: str, most: int, window: int = 60, message: str = "Too many requests", message_km: Optional[str] = None) -> None:
    """Counts one request and refuses it above `most` per window. 0 switches the limit off."""
    if most <= 0:
        return
    n, wait = await _count(key, window)
    if n > most:
        raise AppException(429, "RATE_LIMITED", f"{message}. Wait {wait} seconds and try again.",
                           f"{message_km or 'សំណើច្រើនពេក'}។ សូមរង់ចាំ {wait} វិនាទី រួចព្យាយាមម្តងទៀត។", {"retry_after": wait}, headers={"Retry-After": str(wait)})
