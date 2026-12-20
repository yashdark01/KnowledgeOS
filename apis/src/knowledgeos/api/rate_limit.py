"""Lightweight sliding-window rate limiter middleware (Phase 5 swaps to Redis)."""

from __future__ import annotations

import time
from collections import defaultdict, deque


class SlidingWindowRateLimiter:
    def __init__(self, *, prune_interval: int = 256) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._prune_interval = max(1, prune_interval)
        self._checks = 0

    def prune(self, *, now: float | None = None, window_seconds: int = 60) -> int:
        ts = time.monotonic() if now is None else now
        cutoff = ts - window_seconds
        stale_keys: list[str] = []
        for k, q in self._buckets.items():
            while q and q[0] <= cutoff:
                q.popleft()
            if not q:
                stale_keys.append(k)
        for k in stale_keys:
            del self._buckets[k]
        return len(stale_keys)

    def check(self, key: str, *, limit: int, window_seconds: int = 60) -> tuple[bool, int]:
        now = time.monotonic()
        self._checks += 1
        if self._checks % self._prune_interval == 0:
            self.prune(now=now, window_seconds=window_seconds)
        cutoff = now - window_seconds
        bucket = self._buckets[key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            retry_after = max(1, int(window_seconds - (now - bucket[0])))
            return False, retry_after
        bucket.append(now)
        return True, 0
