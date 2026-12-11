"""The angle from which a proof makes sense, and how close the player is to it."""

from __future__ import annotations

import math

EYE_HEIGHT = 1.7
# Inside this distance and heading error, the pieces lock into place.
LOCK_DISTANCE = 0.8
LOCK_HEADING_DEG = 22.0
# Beyond this the meter reads zero. Wider than the farthest spot is from its proof,
# so the meter already gives a direction right after examining it.
REACH = 9.0


def view_yaw(spot: tuple[float, float], target: tuple[float, float]) -> float:
    return math.degrees(math.atan2(target[0] - spot[0], target[1] - spot[1])) % 360.0


def view_pitch(spot: tuple[float, float], target: tuple[float, float], height: float) -> float:
    distance = math.hypot(target[0] - spot[0], target[1] - spot[1])
    return math.degrees(math.atan2(height - EYE_HEIGHT, distance))


def angle_match(distance: float, heading_error_deg: float) -> float:
    """From 0 (far or looking away) to 1 (the pieces lock)."""
    error = abs((heading_error_deg + 180.0) % 360.0 - 180.0)
    if distance <= LOCK_DISTANCE and error <= LOCK_HEADING_DEG:
        return 1.0
    # The square root makes the last metres count: close but not there reads clearly lower.
    far = max(0.0, distance - LOCK_DISTANCE) / (REACH - LOCK_DISTANCE)
    near = max(0.0, 1.0 - math.sqrt(far))
    facing = max(0.0, 1.0 - max(0.0, error - LOCK_HEADING_DEG) / 90.0)
    # Never reads as complete until both are right.
    return min(0.95, near * (0.3 + 0.7 * facing))
