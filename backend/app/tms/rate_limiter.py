"""Sliding-window rate limiter enforcing < 30 req/min against the TMS sandbox."""

import asyncio
import time
from collections import deque
from typing import Callable, Deque


class SlidingWindowRateLimiter:
    """Async-safe sliding-window rate limiter.

    Guarantees at most `max_requests` calls occur within any `window_seconds`
    rolling interval. Defaulting to 25 req / 60s leaves a safe buffer below
    the TMS sandbox's 30 req/min hard ceiling.
    """

    def __init__(
        self,
        max_requests: int = 25,
        window_seconds: float = 60.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if max_requests <= 0:
            raise ValueError("max_requests must be positive")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive")
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._clock = clock
        self._timestamps: Deque[float] = deque()
        self._lock = asyncio.Lock()

    def _prune(self, now: float) -> None:
        cutoff = now - self.window_seconds
        while self._timestamps and self._timestamps[0] <= cutoff:
            self._timestamps.popleft()

    async def acquire(self) -> float:
        """Wait until a request slot is available. Returns total seconds waited."""
        waited = 0.0
        while True:
            async with self._lock:
                now = self._clock()
                self._prune(now)
                if len(self._timestamps) < self.max_requests:
                    self._timestamps.append(now)
                    return waited
                oldest = self._timestamps[0]
                sleep_for = max(0.0, (oldest + self.window_seconds) - now) + 0.01
            await asyncio.sleep(sleep_for)
            waited += sleep_for

    def current_count(self) -> int:
        self._prune(self._clock())
        return len(self._timestamps)
