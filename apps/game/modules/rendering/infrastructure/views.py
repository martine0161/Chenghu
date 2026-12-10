"""Plain data the renderer needs from the outside world."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TownspersonView:
    x: float
    z: float
    heading: float
    walk: float
    phase: float
    gesture: float
    variant: int
    speech: str | None = None
