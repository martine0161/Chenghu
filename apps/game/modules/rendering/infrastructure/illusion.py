"""Scattered pieces that look like a tiger from exactly one spot.

Each piece belongs to a flat picture standing in front of the viewpoint. It is
then pushed nearer or farther along the line from the viewer's eye, and scaled by
the same factor: from the eye nothing changes, from anywhere else it falls apart.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

EYE_HEIGHT = 1.7
DISTANCE = 5.0
CENTRE_HEIGHT = 2.3
PICTURE_HEIGHT = 2.7
# How much nearer or farther than the picture a piece can float.
DEPTH_RANGE = (0.62, 1.42)

# O orange, K dark stripe, W white fur, Y glowing eye, N nose and pads, C claw
COLOURS: dict[str, tuple[float, float, float]] = {
    "O": (0.92, 0.27, 0.01),
    "K": (0.03, 0.01, 0.01),
    "W": (0.92, 0.86, 0.72),
    "Y": (1.00, 0.85, 0.05),
    "N": (0.30, 0.04, 0.05),
    "C": (0.95, 0.94, 0.86),
}
# How brightly each colour shines. Too much and the bloom washes the stripes out.
GLOW: dict[str, float] = {"O": 0.38, "K": 0.0, "W": 0.35, "Y": 1.5, "N": 0.15, "C": 0.75}

PICTURES: dict[str, tuple[str, ...]] = {
    # A face: what a glance at striped cloth turns into.
    "prejudice": (
        ".OO.........OO.",
        "OKKO.......OKKO",
        "OKKOOOKKKOOOKKO",
        ".OOOKOOKOOKOOO.",
        ".OOOOKOKOKOOOO.",
        "KKOWWOOKOOWWOKK",
        "OOWKYYOOOYYKWOO",
        "KKOKYKOOOKYKOKK",
        "OOOOOOWWWOOOOOO",
        ".KKOWWNNNWWOKK.",
        ".OOWWWWKWWWWOO.",
        "..OWWKKWKKWWO..",
        "...OWWWWWWWO...",
        ".....OOOOO.....",
    ),
    # A crouching tiger, seen from the side.
    "gossip": (
        "..OO..OO...............",
        ".OKKOOKKO............KK",
        ".OOKOKOOO...........OOO",
        "OOYKOOYKOOKOOKOOK...KK.",
        "KOOOOOOOKOKOOKOOKOO.OO.",
        "WWNNWWOOKOKOOKOOKOOKKO.",
        ".WWWWOOOKOKOOKOOKOKOO..",
        "..WWOOOOKOWWWWWOKOKOO..",
        "...OKOWOOWWWWWWOOOKOO..",
        "...OOO.KKK.....OOO.KKK.",
        "..WWW..WWW....WWW..WWW.",
    ),
    # A raised paw: claws, four toes and the big pad.
    "condemnation": (
        ".....C....C......",
        "....CC....CC.....",
        ".C..OOO..OOO..C..",
        ".CC.ONNO.ONNO.CC.",
        ".OOOONNO.ONNOOOO.",
        "ONNOOOOO.OOOOONNO",
        "ONNOO.......OONNO",
        "OOOO..OOOOO..OOOO",
        ".....OONNNOO.....",
        "...OOONNNNNOOO...",
        "..OKONNNNNNNOKO..",
        "..OONNNNNNNNNOO..",
        "..OKONNOOONNOKO..",
        "...OOOOOOOOOOO...",
        "....OKOOOOOKO....",
    ),
}


@dataclass(frozen=True)
class Piece:
    """One scrap: where it floats, how big it is and how it tumbles when broken."""

    position: tuple[float, float, float]
    size: float
    colour: tuple[float, float, float]
    glow: float
    tumble: tuple[float, float, float]


def viewing_basis() -> tuple[tuple[float, float, float], ...]:
    """Right, up and forward of the viewer, who looks down the street (-z) and a bit up."""
    rise = CENTRE_HEIGHT - EYE_HEIGHT
    length = math.hypot(rise, DISTANCE)
    forward = (0.0, rise / length, -DISTANCE / length)
    up = (0.0, DISTANCE / length, rise / length)
    return (1.0, 0.0, 0.0), up, forward


def build_pieces(sector_id: str, spot: tuple[float, float]) -> list[Piece]:
    """The pieces of one picture, as seen from `spot` (x, z)."""
    picture = PICTURES[sector_id]
    rows, columns = len(picture), len(picture[0])
    cell = PICTURE_HEIGHT / rows
    right, up, _ = viewing_basis()
    eye = (spot[0], EYE_HEIGHT, spot[1])
    centre = (spot[0], CENTRE_HEIGHT, spot[1] - DISTANCE)
    # Same scraps every match, so the picture can be checked.
    dice = random.Random(sector_id)
    pieces = []
    for row, line in enumerate(picture):
        for column, key in enumerate(line):
            if key == ".":
                continue
            u = (column - (columns - 1) / 2) * cell
            v = ((rows - 1) / 2 - row) * cell
            depth = dice.uniform(*DEPTH_RANGE)
            position = tuple(
                e + (c + r * u + t * v - e) * depth
                for e, c, r, t in zip(eye, centre, right, up, strict=True)
            )
            pieces.append(
                Piece(
                    position=position,
                    size=cell * depth,
                    colour=COLOURS[key],
                    glow=GLOW[key],
                    tumble=(dice.uniform(-1, 1), dice.uniform(-1, 1), dice.uniform(-1, 1)),
                )
            )
    return pieces


def scatter(player: tuple[float, float], spot: tuple[float, float]) -> float:
    """0 when the player is on the spot, 1 once they have clearly stepped away."""
    offset = math.hypot(player[0] - spot[0], player[1] - spot[1])
    return max(0.0, min(1.0, (offset - 0.2) / 1.2))
