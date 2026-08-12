"""Retry strategy — only for transient failures."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Callable, Coroutine, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")

# Transient error types that warrant retry
TRANSIENT_ERRORS: tuple[type[Exception], ...] = (
    TimeoutError,
    ConnectionError,
    OSError,
)


def retry_transient(
    func: Callable[..., Coroutine[Any, Any, T]],
    max_retries: int = 3,
    base_delay: float = 1.0,
) -> Callable[..., Coroutine[Any, Any, T]]:
    """Decorator that retries transient failures with exponential backoff."""
    async def wrapper(*args: Any, **kwargs: Any) -> T:
        last_exception: Exception | None = None
        for attempt in range(max_retries):
            try:
                return await func(*args, **kwargs)
            except TRANSIENT_ERRORS as e:
                last_exception = e
                delay = base_delay * (2 ** attempt)
                logger.warning(
                    "Transient error (attempt %d/%d): %s. Retrying in %.1fs",
                    attempt + 1, max_retries, e, delay,
                )
                await asyncio.sleep(delay)
            except Exception:
                raise  # Do NOT retry non-transient errors

        raise last_exception  # type: ignore[misc]

    return wrapper
