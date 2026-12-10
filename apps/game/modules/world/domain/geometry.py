"""Shared spatial value objects for the world domain."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Vec3:
    x: float
    y: float
    z: float

    def distance_xz(self, other: Vec3) -> float:
        return math.hypot(self.x - other.x, self.z - other.z)
