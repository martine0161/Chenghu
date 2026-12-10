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


class PausableClock:
    """Wraps a clock and hides the time spent paused."""

    def __init__(self, base: ClockPort) -> None:
        self._base = base
        self._paused_at: float | None = None
        self._paused_total = 0.0

    @property
    def paused(self) -> bool:
        return self._paused_at is not None

    def pause(self) -> None:
        if self._paused_at is None:
            self._paused_at = self._base.now()

    def resume(self) -> None:
        if self._paused_at is not None:
            self._paused_total += self._base.now() - self._paused_at
            self._paused_at = None

    def now(self) -> float:
        current = self._paused_at if self._paused_at is not None else self._base.now()
        return current - self._paused_total
