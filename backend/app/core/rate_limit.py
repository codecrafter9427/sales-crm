"""Simple in-memory rate limiter (single-process portfolio MVP)."""

from __future__ import annotations

import time
from collections import defaultdict
from threading import Lock

from app.core.errors import ApiError

_lock = Lock()
_buckets: dict[str, list[float]] = defaultdict(list)


def check_rate_limit(
    key: str,
    *,
    limit: int,
    window_seconds: float,
    code: str = "rate_limited",
    message: str = "Too many requests; try again later",
) -> None:
    """Raise ApiError 429 when `key` exceeds `limit` hits in `window_seconds`."""
    now = time.monotonic()
    cutoff = now - window_seconds
    with _lock:
        hits = [t for t in _buckets[key] if t >= cutoff]
        if len(hits) >= limit:
            _buckets[key] = hits
            raise ApiError(
                status_code=429,
                code=code,
                message=message,
                details={"limit": limit, "window_seconds": window_seconds},
            )
        hits.append(now)
        _buckets[key] = hits


def reset_rate_limits() -> None:
    """Test helper — clear all buckets."""
    with _lock:
        _buckets.clear()
