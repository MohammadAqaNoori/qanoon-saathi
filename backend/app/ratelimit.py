import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

_hits: dict[str, deque[float]] = defaultdict(deque)


def rate_limit(name: str, limit: int, per_seconds: int):
    """Sliding-window limiter keyed by client IP. In-process; swap for Redis if you run >1 worker."""

    def dep(request: Request):
        key = f"{name}:{request.client.host if request.client else 'unknown'}"
        now = time.monotonic()
        q = _hits[key]
        while q and now - q[0] > per_seconds:
            q.popleft()
        if len(q) >= limit:
            raise HTTPException(429, "Too many requests. Please wait a moment and try again.")
        q.append(now)

    return dep


def reset() -> None:
    _hits.clear()
