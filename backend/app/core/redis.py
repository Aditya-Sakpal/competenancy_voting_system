"""Redis client lifecycle and a thin helper API.

Redis backs three concerns in this prototype:

* a question/embedding cache for the Claude service,
* token-bucket rate limiting, and
* lightweight session bookkeeping.

The client is created lazily and shared process-wide. All helpers degrade
gracefully: if Redis is unavailable the application keeps working (caching and
rate limiting simply become no-ops) so the prototype stays demonstrable.
"""

from __future__ import annotations

from typing import Any

import redis.asyncio as aioredis

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_redis: aioredis.Redis | None = None


async def init_redis() -> None:
    """Initialise the shared Redis connection pool."""
    global _redis
    if _redis is not None:
        return
    try:
        _redis = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
        await _redis.ping()
        logger.info("Connected to Redis", url=settings.redis_url)
    except Exception as exc:  # pragma: no cover - depends on environment
        logger.warning("Redis unavailable; cache/rate-limit disabled", error=str(exc))
        _redis = None


async def close_redis() -> None:
    """Close the Redis connection pool on shutdown."""
    global _redis
    if _redis is not None:
        await _redis.aclose()
        _redis = None


def get_redis() -> aioredis.Redis | None:
    """Return the shared Redis client, or ``None`` if it is unavailable."""
    return _redis


async def cache_get(key: str) -> str | None:
    """Fetch a cached value, returning ``None`` on miss or when Redis is down."""
    if _redis is None:
        return None
    try:
        return await _redis.get(key)
    except Exception as exc:  # pragma: no cover
        logger.warning("cache_get failed", key=key, error=str(exc))
        return None


async def cache_set(key: str, value: str, ttl: int | None = None) -> None:
    """Store a value with an optional TTL (defaults to the configured TTL)."""
    if _redis is None:
        return
    try:
        await _redis.set(key, value, ex=ttl or settings.cache_ttl_seconds)
    except Exception as exc:  # pragma: no cover
        logger.warning("cache_set failed", key=key, error=str(exc))


async def incr_with_expiry(key: str, ttl_seconds: int) -> int:
    """Atomically increment a counter, setting its TTL on first creation.

    Used by the token-bucket rate limiter. Returns the post-increment count, or
    ``0`` when Redis is unavailable (which the caller treats as "allow").
    """
    if _redis is None:
        return 0
    try:
        async with _redis.pipeline(transaction=True) as pipe:
            await pipe.incr(key)
            await pipe.expire(key, ttl_seconds, nx=True)
            result: list[Any] = await pipe.execute()
        return int(result[0])
    except Exception as exc:  # pragma: no cover
        logger.warning("incr_with_expiry failed", key=key, error=str(exc))
        return 0


async def set_add(key: str, member: str, ttl_seconds: int | None = None) -> None:
    """Add a member to a Redis set (used for cheap exact-duplicate tracking)."""
    if _redis is None:
        return
    try:
        await _redis.sadd(key, member)
        if ttl_seconds:
            await _redis.expire(key, ttl_seconds)
    except Exception as exc:  # pragma: no cover
        logger.warning("set_add failed", key=key, error=str(exc))


async def set_is_member(key: str, member: str) -> bool:
    """Return whether ``member`` exists in the Redis set ``key``."""
    if _redis is None:
        return False
    try:
        return bool(await _redis.sismember(key, member))
    except Exception as exc:  # pragma: no cover
        logger.warning("set_is_member failed", key=key, error=str(exc))
        return False
