"""Retry decorator with exponential backoff and jitter.

Implemented from scratch (rather than pulling in a dependency such as
``tenacity``) to keep the runtime dependency surface small and to make the
backoff/jitter behaviour explicit and easy to unit test.
"""

from __future__ import annotations

import functools
import logging
import random
import time
from collections.abc import Callable
from typing import TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


def retry(
    *,
    max_attempts: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 30.0,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
    jitter: float = 0.1,
    sleep: Callable[[float], None] = time.sleep,
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Retry a callable with exponential backoff.

    Args:
        max_attempts: Total number of attempts before giving up (>= 1).
        base_delay: Delay in seconds before the first retry.
        max_delay: Upper bound on the computed delay.
        exceptions: Exception types that should trigger a retry.
        jitter: Fractional random jitter applied to each delay (0.1 == +/-10%).
        sleep: Sleep function, injectable for deterministic tests.

    Raises:
        ValueError: If ``max_attempts`` is less than 1.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args: object, **kwargs: object) -> T:
            attempt = 1
            while True:
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    if attempt >= max_attempts:
                        logger.error(
                            "%s failed after %d attempt(s): %s",
                            func.__qualname__,
                            attempt,
                            exc,
                        )
                        raise
                    delay = min(base_delay * (2 ** (attempt - 1)), max_delay)
                    delay += delay * random.uniform(-jitter, jitter)
                    delay = max(delay, 0.0)
                    logger.warning(
                        "%s failed (attempt %d/%d): %s -- retrying in %.2fs",
                        func.__qualname__,
                        attempt,
                        max_attempts,
                        exc,
                        delay,
                    )
                    sleep(delay)
                    attempt += 1

        return wrapper

    return decorator
