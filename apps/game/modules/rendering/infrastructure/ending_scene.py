"""The scene that keeps playing behind the results: walking out, or being caught.

Pure maths: given how long the ending has been on screen, where the camera is and
where the actors are.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

Vector = tuple[float, float, float]

ENDED = ("victory_full", "victory_bitter", "defeat_caught", "defeat_timeout")

# About as long as the narrator speaks.
WALK_SEC = 30.0
WALK_START_Z = 15.0
# Well past the wall of the gate.
WALK_END_Z = 29.0
# The camera follows from behind and stays inside, watching the figure leave.
CAMERA_LAG = 4.2
CAMERA_STOP_Z = 20.5

# Where the player lies when the tiger gets them: open street, nothing in the way.
MAULED_EYE = (0.0, 0.95, 2.0)
# Far enough for the whole head to be in view.
TIGER_DISTANCE = 2.55


@dataclass(frozen=True)
class EndingShot:
    camera: Vector
    yaw_deg: float = 0.0
    pitch_deg: float = 0.0
    roll_deg: float = 0.0
    # (x, z) of the player's character walking out, and how much it is walking.
    walker: tuple[float, float] | None = None
    stride: float = 0.0
    tiger: Vector | None = None
    roaring: bool = False


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def violence(elapsed: float) -> float:
    """How hard the tiger shakes: brutal at first, then a slow tug behind the text."""
    return 0.14 + 0.86 * math.exp(-max(0.0, elapsed - 1.8) / 1.1)


def _walking_out(elapsed: float) -> EndingShot:
    t = _clamp(elapsed / WALK_SEC)
    walker_z = WALK_START_Z + (WALK_END_Z - WALK_START_Z) * t
    camera_z = min(walker_z - CAMERA_LAG, CAMERA_STOP_Z)
    # To one side, so the figure is not hidden by the text; nearer the middle at the arch.
    camera_x = 2.1 - 1.3 * _clamp((camera_z - 14.0) / (CAMERA_STOP_Z - 14.0))
    return EndingShot(
        camera=(camera_x, 2.2, camera_z),
        pitch_deg=-7.0,
        walker=(0.0, walker_z),
        stride=0.75 if t < 1.0 else 0.0,
    )


def _mauled(elapsed: float) -> EndingShot:
    force = violence(elapsed)
    x, y, z = MAULED_EYE
    lunge = force * 0.4 * max(0.0, math.sin(elapsed * 6.5))
    return EndingShot(
        camera=(
            x + force * 0.16 * math.sin(elapsed * 29.0),
            y + force * 0.12 * math.sin(elapsed * 37.0 + 1.0),
            z,
        ),
        yaw_deg=force * 6.0 * math.sin(elapsed * 13.0),
        pitch_deg=5.0 + force * 5.0 * math.sin(elapsed * 23.0),
        # Lying on the ground, head tilted.
        roll_deg=4.0 + force * 12.0 * math.sin(elapsed * 17.0),
        tiger=(x + force * 0.35 * math.sin(elapsed * 11.0), 0.0, z + TIGER_DISTANCE - lunge),
        roaring=force > 0.5,
    )


def ending_shot(outcome: str, escaped: bool, elapsed: float) -> EndingShot | None:
    """None while the match is still going."""
    if outcome not in ENDED:
        return None
    if escaped or outcome.startswith("victory"):
        return _walking_out(elapsed)
    return _mauled(elapsed)
