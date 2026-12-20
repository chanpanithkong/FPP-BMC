"""Standalone distributed housekeeping sweep worker (Redis-coordinated with PostgreSQL fallback).

Run via:
    python -m app.worker
"""
import asyncio
import logging
import signal
import uuid

from app.core.config import get_settings
from app.services.jobs import run_jobs

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("app.worker")


async def _acquire_redis_lock(redis_url: str, lock_key: str, token: str, ttl_seconds: int) -> tuple[bool, object | None]:
    if not redis_url:
        return True, None
    try:
        import redis.asyncio as aioredis  # type: ignore

        client = aioredis.from_url(redis_url, decode_responses=True, socket_connect_timeout=3)
        acquired = await client.set(lock_key, token, nx=True, ex=ttl_seconds)
        if not acquired:
            await client.aclose()
            return False, None
        return True, client
    except Exception as exc:
        logger.warning("Redis lock unavailable (%s); falling back to database lock", exc)
        return True, None


async def _release_redis_lock(client: object | None, lock_key: str, token: str) -> None:
    if client is None:
        return
    try:
        # Release only if we still own the lock
        lua = "if redis.call('get', KEYS[1]) == ARGV[1] then return redis.call('del', KEYS[1]) else return 0 end"
        await client.eval(lua, 1, lock_key, token)  # type: ignore[attr-defined]
        await client.aclose()  # type: ignore[attr-defined]
    except Exception:
        pass


async def run_sweep_once() -> dict[str, str]:
    settings = get_settings()
    interval = max(30, int(settings.HOUSEKEEPING_INTERVAL_SECONDS))
    lock_key = "kampufarm:worker:sweep_lock"
    token = str(uuid.uuid4())
    acquired, redis_client = await _acquire_redis_lock(settings.REDIS_URL, lock_key, token, max(55, interval * 2))
    if not acquired:
        return {}
    try:
        return await run_jobs()
    finally:
        await _release_redis_lock(redis_client, lock_key, token)


async def main() -> None:
    settings = get_settings()
    interval = max(30, int(settings.HOUSEKEEPING_INTERVAL_SECONDS))
    stop = asyncio.Event()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop.set)
        except NotImplementedError:
            # Windows event loop
            pass

    logger.info(
        "KampuFarm sweep worker started (interval=%ss, redis=%s)",
        interval,
        "enabled" if settings.REDIS_URL else "fallback-db",
    )
    while not stop.is_set():
        try:
            done = await run_sweep_once()
            if done:
                logger.info("Sweep completed: %s", done)
        except Exception as exc:
            logger.exception("Sweep iteration error: %s", exc)
        try:
            await asyncio.wait_for(stop.wait(), timeout=interval)
        except asyncio.TimeoutError:
            continue
    logger.info("KampuFarm sweep worker stopped")


if __name__ == "__main__":
    asyncio.run(main())
