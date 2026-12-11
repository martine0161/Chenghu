"""The giant claw shadow on the plaza wall: a pine branch swaying before a lamp.

Pure geometry: flat strokes in the plane of the wall, animated by rotating the whole
hand around its wrist.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

# The wall stands just behind the southern edge of the walkable area.
WALL_Z = -25.5
WALL_WIDTH = 9.0
WALL_HEIGHT = 5.4
WRIST = (-3.6, 1.5)

# Each talon: start angle in radians (0 = right, pi/2 = up) and how sharply it hooks.
# Four long, curved tiger talons plus a lower dewclaw give an unmistakable beast silhouette.
_FINGERS = (
    (1.78, -0.48),
    (1.36, -0.45),
    (0.95, -0.42),
    (0.54, -0.38),
    (0.12, -0.32),
)
_SEGMENTS = ((1.15, 0.34), (0.95, 0.23), (0.72, 0.12), (0.50, 0.03))


@dataclass(frozen=True)
class Stroke:
    x: float
    y: float
    angle: float
    length: float
    width: float


def fingertips(time_s: float) -> list[tuple[float, float]]:
    """Where each of the four claws ends, from the highest to the lowest."""
    strokes = claw_strokes(time_s)
    last = strokes[len(_SEGMENTS) :: len(_SEGMENTS)]
    tips = [
        (s.x + math.cos(s.angle) * s.length / 2.3, s.y + math.sin(s.angle) * s.length / 2.3)
        for s in last
    ]
    return sorted(tips, key=lambda tip: -tip[1])


def claw_strokes(time_s: float) -> list[Stroke]:
    """Strokes of the shadow at a given time, in wall coordinates."""
    sway = math.sin(time_s * 1.3) * 0.11 + math.sin(time_s * 3.1) * 0.035
    strokes = [_stroke(WRIST, 1.15 + sway, 1.0, 0.75)[0]]
    palm = _stroke(WRIST, 1.15 + sway, 0.75, 0.75)[1]
    for index, (angle, hook) in enumerate(_FINGERS):
        point = palm
        heading = angle + sway * (1.0 + index * 0.15)
        for length, width in _SEGMENTS:
            stroke, point = _stroke(point, heading, length, width)
            strokes.append(stroke)
            heading += hook
    return strokes


def _stroke(
    start: tuple[float, float], angle: float, length: float, width: float
) -> tuple[Stroke, tuple[float, float]]:
    dx, dy = math.cos(angle) * length, math.sin(angle) * length
    end = (start[0] + dx, start[1] + dy)
    # A little overlap hides the joints.
    return Stroke(start[0] + dx / 2, start[1] + dy / 2, angle, length * 1.15, width), end
