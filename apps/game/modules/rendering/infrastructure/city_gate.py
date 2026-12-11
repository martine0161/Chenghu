"""The way out of the market: where the doors are and how the escape is filmed."""

from __future__ import annotations

# The wall stands just past the point where the player can walk.
GATE_Z = 24.4
DOOR_WIDTH = 2.4
DOOR_HEIGHT = 4.5
# Degrees each door turns outwards when fully open.
DOOR_OPEN_DEG = 105.0
# The doors take this long to swing, ending when the chase says the gate is open.
SWING_SEC = 2.5
GLIDE_SEC = 3.2
GLIDE_END_Z = 30.5


def door_swing(outcome: str, opens_in_sec: float) -> float:
    """0.0 closed, 1.0 open."""
    if outcome in ("awakening", "in_progress"):
        return 0.0
    return max(0.0, min(1.0, 1.0 - opens_in_sec / SWING_SEC))


def escape_glide(start: tuple[float, float, float], elapsed: float) -> tuple[float, float, float]:
    """Where the camera is, ``elapsed`` seconds after the player reached the gate."""
    t = max(0.0, min(1.0, elapsed / GLIDE_SEC))
    eased = t * t * (3.0 - 2.0 * t)
    x, y, z = start
    # It moves to the middle of the arch before going through it.
    centred = min(1.0, eased * 2.5)
    return x * (1.0 - centred), y, z + (GLIDE_END_Z - z) * eased
