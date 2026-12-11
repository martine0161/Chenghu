"""A faint line of chevrons on the floor, pointing the way to the next step."""

from __future__ import annotations

import math

FIRST = 1.8  # metres ahead of the player
SPACING = 1.1
COUNT = 5
STOP_SHORT = 2.5  # it leads to the place, it does not point at the exact object
PULSE_SPEED = 2.2


def trail_chevrons(
    start: tuple[float, float], goal: tuple[float, float], ticks_s: float
) -> list[tuple[float, float, float, float]]:
    """(x, z, heading, brightness) of each chevron; the light travels towards the goal."""
    dx, dz = goal[0] - start[0], goal[1] - start[1]
    length = math.hypot(dx, dz)
    if length < FIRST + STOP_SHORT:
        return []
    ux, uz = dx / length, dz / length
    heading = math.atan2(dx, dz)
    chevrons = []
    for index in range(COUNT):
        ahead = FIRST + index * SPACING
        if ahead > length - STOP_SHORT:
            break
        wave = 0.5 + 0.5 * math.sin(ticks_s * PULSE_SPEED * 2.0 - index * 1.2)
        chevrons.append((start[0] + ux * ahead, start[1] + uz * ahead, heading, 0.45 + 0.55 * wave))
    return chevrons
