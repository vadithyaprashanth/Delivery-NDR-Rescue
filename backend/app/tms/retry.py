"""Exponential backoff with full jitter retry helper."""

import asyncio
import random
from typing import Awaitable, Callable, Tuple, Type, TypeVar

import httpx

T = TypeVar("T")


class RetryableError(Exception):
    """Raised when an HTTP response is transient (5xx, 429, or dropped response)."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def compute_backoff_delay(attempt: int, base_delay: float = 0.5, max_delay: float = 10.0) -> float:
    """Full jitter: uniform(0, min(max_delay, base_delay * 2**attempt))."""
    cap = min(max_delay, base_delay * (2 ** attempt))
    return random.uniform(0.0, cap)


async def retry_with_backoff(
    operation: Callable[[int], Awaitable[T]],
    max_retries: int = 4,
    base_delay: float = 0.5,
    max_delay: float = 10.0,
    retryable_exceptions: Tuple[Type[BaseException], ...] = (
        RetryableError,
        httpx.TimeoutException,
        httpx.TransportError,
    ),
) -> Tuple[T, int]:
    """Execute `operation(attempt_number)` with exponential backoff + jitter.

    Returns `(result, attempts_used)`.
    """
    last_exc: BaseException | None = None
    for attempt in range(max_retries + 1):
        try:
            result = await operation(attempt + 1)
            return result, attempt + 1
        except retryable_exceptions as exc:
            last_exc = exc
            if attempt >= max_retries:
                break
            delay = compute_backoff_delay(attempt, base_delay=base_delay, max_delay=max_delay)
            await asyncio.sleep(delay)
    assert last_exc is not None
    raise last_exc
