"""A small per-process store for expensive market-wide reads. Whatever depends on the caller's rights must have them in its key."""
import asyncio
import time
from typing import Any, Awaitable, Callable, Hashable

from app.core.config import get_settings

_MAX = 500
_store: dict[Hashable, tuple[float, Any]] = {}
_busy: dict[Hashable, asyncio.Lock] = {}


async def remember(key: Hashable, load: Callable[[], Awaitable[Any]], keep: Callable[[Any], bool] = lambda _: True) -> Any:
    ttl = get_settings().MARKET_CACHE_SECONDS
    if ttl <= 0:
        return await load()
    hit = _store.get(key)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    # Callers that arrive together wait for one read instead of each starting their own.
    lock = _busy.setdefault(key, asyncio.Lock())
    async with lock:
        hit = _store.get(key)
        if hit and hit[0] > time.monotonic():
            return hit[1]
        try:
            return await _load(key, load, ttl, keep)
        finally:
            _busy.pop(key, None)


async def _load(key: Hashable, load: Callable[[], Awaitable[Any]], ttl: int, keep: Callable[[Any], bool]) -> Any:
    value = await load()
    if not keep(value):
        return value
    if len(_store) >= _MAX:
        now = time.monotonic()
        for k in [k for k, (end, _) in _store.items() if end <= now] or list(_store):
            _store.pop(k, None)
    _store[key] = (time.monotonic() + ttl, value)
    return value
