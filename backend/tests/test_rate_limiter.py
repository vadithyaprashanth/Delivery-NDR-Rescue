"""Unit tests for M2 sliding-window rate limiter."""

import asyncio
import pytest

from app.tms.rate_limiter import SlidingWindowRateLimiter


@pytest.mark.asyncio
async def test_rate_limiter_allows_within_budget():
    limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=60.0)
    waits = []
    for _ in range(5):
        waits.append(await limiter.acquire())
    assert all(w == 0.0 for w in waits)
    assert limiter.current_count() == 5


@pytest.mark.asyncio
async def test_rate_limiter_waits_when_budget_exhausted():
    now = [100.0]

    def fake_clock():
        return now[0]

    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=0.2, clock=fake_clock)
    await limiter.acquire()
    await limiter.acquire()

    async def advance_clock():
        await asyncio.sleep(0.05)
        now[0] += 0.25

    task = asyncio.create_task(advance_clock())
    waited = await limiter.acquire()
    await task
    assert waited > 0.0
    assert limiter.current_count() == 1
