"""Fixed-window rate limiting backed by Redis.

Used both for the generic per-client API budget (wired into a FastAPI
dependency) and the stricter, dedicated budget for the expensive
question-generation path. When Redis is unavailable the limiter fails open so
the prototype stays usable.
"""

from __future__ import annotations

from app.core.config import settings
from app.core.redis import incr_with_expiry


class RateLimitExceeded(Exception):
    """Raised when an identifier exceeds its allotted requests for the window."""

    def __init__(self, retry_after: int) -> None:
        self.retry_after = retry_after
        super().__init__("Rate limit exceeded")


async def enforce_rate_limit(
    identifier: str,
    limit: int | None = None,
    window_seconds: int = 60,
) -> None:
    """Increment the window counter for ``identifier`` and enforce ``limit``.

    Raises :class:`RateLimitExceeded` if the count exceeds the limit. Fails open
    (no-op) when Redis is unavailable.
    """
    if not settings.rate_limit_enabled:
        return
    effective_limit = limit if limit is not None else settings.rate_limit_per_minute
    key = f"ratelimit:{identifier}:{window_seconds}"
    count = await incr_with_expiry(key, window_seconds)
    if count == 0:  # Redis unavailable — fail open.
        return
    if count > effective_limit:
        await_seconds = window_seconds
        raise RateLimitExceeded(retry_after=await_seconds)
