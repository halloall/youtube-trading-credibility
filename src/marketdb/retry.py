"""Small retry helper for network calls. Records failures instead of hiding them."""

from __future__ import annotations

import time
from typing import Callable, TypeVar

T = TypeVar("T")


def with_retries(
    fn: Callable[[], T],
    attempts: int = 4,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    what: str = "request",
    log: Callable[[str], None] = print,
) -> T:
    """Call fn and retry on any exception with exponential backoff."""
    last: Exception | None = None
    for i in range(attempts):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - callers record the final failure
            last = exc
            if i == attempts - 1:
                break
            delay = min(max_delay, base_delay * (2**i))
            log(f"[retry] {what}: attempt {i + 1}/{attempts} failed: {exc!r}; sleep {delay:.1f}s")
            time.sleep(delay)
    raise RuntimeError(f"{what} failed after {attempts} attempts: {last!r}") from last
