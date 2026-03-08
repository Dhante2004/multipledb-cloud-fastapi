from __future__ import annotations

import time
from fastapi import HTTPException, Request

from app.core.config import Settings
from app.db.redis import connect as redis_connect


def enforce_api_key(request: Request, settings: Settings) -> None:
    """
    Enforce API key if enabled.
    If disabled, do nothing.
    """
    if not settings.api_key_enabled:
        return

    incoming = request.headers.get("X-API-Key")
    if not incoming or incoming != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")


def rate_limit_ip(request: Request, limit: int = 100, window_seconds: int = 60) -> None:
    """
    Rate limit per client IP using Redis.

    - key: rl:{ip}:{window_start}
    - count via INCR
    - expire in window_seconds

    If Redis is unavailable, we skip rate limiting.
    """
    client = redis_connect()
    if not client:
        return

    try:
        ip = request.client.host if request.client else "unknown"
        window_start = int(time.time() // window_seconds)
        key = f"rl:{ip}:{window_start}"

        count = client.incr(key)
        if count == 1:
            client.expire(key, window_seconds)

        if count > limit:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
    except HTTPException:
        raise
    except Exception:
        # Redis down or network issue -> skip rate limiting
        return