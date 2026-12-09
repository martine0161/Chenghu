"""Deterministic clock port and implementations."""

from __future__ import annotations

import time
from typing import Protocol


class ClockPort(Protocol):
    """Abstract monotonic clock for deterministic game timing."""

    def now(self) -> float:
        """Return current monotonic time in seconds."""
        ...


class SystemClock:
    """Production monotonic clock."""

    def now(self) -> float:
        return time.monotonic()


class FakeClock:
    """Controllable clock for unit and E2E simulation tests."""

    def __init__(self, initial: float = 0.0) -> None:
        self._now = initial

    def now(self) -> float:
        return self._now

    def advance(self, seconds: float) -> float:
        self._now += seconds
        return self._now
