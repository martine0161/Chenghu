"""Scattered pieces that make a picture from exactly one angle.

Each piece belongs to a flat picture standing over a proof. It is pushed nearer
or farther along the line from the viewer's eye, and scaled by the same factor:
from that eye nothing changes, from anywhere else it falls apart. Every piece
also has a second place, so the tiger the witness saw can turn into what was
really there.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

EYE_HEIGHT = 1.7
# Height in metres of each picture.
HEIGHTS = {"prejudice": 1.9, "gossip": 1.7, "condemnation": 3.0}
# In front of the lamp-lit wall the pieces need less light of their own.
BRIGHTNESS = {"prejudice": 1.0, "gossip": 0.8, "condemnation": 0.25}
# How much nearer or farther than the picture a piece can float.
DEPTH_RANGE = (0.68, 1.32)
# Pieces never sink below this.
FLOOR = 0.05

# O orange, K dark stripe, W white, Y glowing eye, N nose, C claw,
# T tan fur, B bark, G pine needles, S stone, F flame
COLOURS: dict[str, tuple[float, float, float]] = {
    "O": (0.92, 0.27, 0.01),
    "K": (0.03, 0.01, 0.01),
    "W": (0.92, 0.86, 0.72),
    "Y": (1.00, 0.85, 0.05),
    "N": (0.30, 0.04, 0.05),
    "C": (0.95, 0.94, 0.86),
    "T": (0.40, 0.18, 0.05),
    "B": (0.09, 0.04, 0.02),
    "G": (0.05, 0.33, 0.10),
    "S": (0.38, 0.40, 0.44),
    "F": (1.00, 0.55, 0.08),
}
# How brightly each colour shines. Too much and the bloom washes the stripes out.
GLOW: dict[str, float] = {
    "O": 0.38, "K": 0.0, "W": 0.35, "Y": 1.5, "N": 0.15, "C": 0.75,
    "T": 0.12, "B": 0.0, "G": 0.45, "S": 0.20, "F": 1.5,
}

# What the witness saw.
TIGERS: dict[str, tuple[str, ...]] = {
    # A face peeking from behind the striped cloth.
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
    # A tiger walking over the prints.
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
    # A tiger reared up, scratching the wall.
    "condemnation": (
        "K.K.K............",
        "K.K.K............",
        "K.K.K..OO..OO....",
        "C.C.C..OOOOOO....",
        "OOOOO.OKOOOKOO...",
        ".OOOO.OOYOOYOO...",
        "..OKOOWWOOKKOO...",
        "...OOOWNWOOOO....",
        "....OOWWOOOO.....",
        "....KKOOOKKKO....",
        "....OOOOOOOOOO...",
        "....OKKKOOKKOO..K",
        ".....OOOOOOOOO.OO",
        ".....KKOOOKKOOOO.",
        "....OOO...OOOKO..",
        "...WWW.....WWW...",
    ),
}

# What was really there. Same size as its tiger.
TRUTHS: dict[str, tuple[str, ...]] = {
    # Freshly dyed silk hanging from a rod.
    "prejudice": (
        "......SSS......",
        "..BBBBBSBBBBB..",
        "....OOOOOOO....",
        "....OOOOOOO....",
        "....KKKKKKK....",
        "....OOOOOOO....",
        "....OOOOOOO....",
        "....KKKKKKK....",
        "....OOOOOOO....",
        "....OOOOOOO....",
        "....KKKKKKK....",
        "....OOOOOOO....",
        "....OOOOOOO....",
        "....O.OO.O.....",
    ),
    # A small dog with its bone.
    "gossip": (
        ".......................",
        "....................TT.",
        "...BBTTT............TT.",
        "..BBTTTTT..........TT..",
        "..BBTKTTT.........TT...",
        "KKTTTTTTTTTTTTTTTTT....",
        "TTTTTTTTTTTTTTTTTTT....",
        "......TTTTTTTTTTTTT....",
        "W.W...TT..TT...TT..TT..",
        "WWWW..TT..TT...TT..TT..",
        "W.W..WWW.WWW..WWW.WWW..",
    ),
    # A twisted pine branch in front of a flame.
    "condemnation": (
        "..GG.............",
        ".GGGG..GG........",
        "..GGB.GGGG.......",
        "....BB.GB........",
        ".GG..BB.B...GG...",
        "GGGBBBBBBB.GGGG..",
        ".GG....BBB..BG...",
        "........BBBBB....",
        ".GGGBBBBBB.......",
        "..GG....BB.......",
        "........BB.......",
        ".........BB..F...",
        ".........BB.FFF..",
        ".........BB.FYF..",
        "........BBBBSSS..",
        ".......BBBB.SSS..",
    ),
}


@dataclass(frozen=True)
class Look:
    """How a piece looks in one of the two pictures. Size 0 means it is not in it."""

    position: tuple[float, float, float]
    size: float
    colour: tuple[float, float, float]
    glow: float


@dataclass(frozen=True)
class Piece:
    tiger: Look
    truth: Look
    tumble: tuple[float, float, float]


Vector = tuple[float, float, float]


def viewing_basis(spot: tuple[float, float], target: Vector) -> tuple[Vector, Vector, Vector]:
    """Right, up and forward of a viewer on `spot` (x, z) looking at `target`."""
    dx, dy, dz = target[0] - spot[0], target[1] - EYE_HEIGHT, target[2] - spot[1]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    forward = (dx / length, dy / length, dz / length)
    flat = math.hypot(dx, dz)
    right = (-dz / flat, 0.0, dx / flat)
    up = (
        right[1] * forward[2] - right[2] * forward[1],
        right[2] * forward[0] - right[0] * forward[2],
        right[0] * forward[1] - right[1] * forward[0],
    )
    return right, up, forward


def cells(picture: tuple[str, ...], height: float) -> list[tuple[float, float, str]]:
    """(across, up, colour key) of every painted cell, from the picture's centre."""
    rows, columns = len(picture), len(picture[0])
    cell = height / rows
    painted = [
        ((column - (columns - 1) / 2) * cell, ((rows - 1) / 2 - row) * cell, key)
        for row, line in enumerate(picture)
        for column, key in enumerate(line)
        if key != "."
    ]
    # Left to right, so each piece travels a short way when the picture changes.
    return sorted(painted, key=lambda item: (item[0], item[1]))


def build_pieces(sector_id: str, spot: tuple[float, float], target: Vector) -> list[Piece]:
    """The pieces of one illusion, as seen from `spot` looking at `target`."""
    height = HEIGHTS[sector_id]
    tiger = cells(TIGERS[sector_id], height)
    truth = cells(TRUTHS[sector_id], height)
    cell = height / len(TIGERS[sector_id])
    right, up, _ = viewing_basis(spot, target)
    eye = (spot[0], EYE_HEIGHT, spot[1])
    count = max(len(tiger), len(truth))
    # Same pieces every match, so the pictures can be checked.
    dice = random.Random(sector_id)

    def flat(across: float, rise: float) -> Vector:
        return tuple(t + r * across + u * rise for t, r, u in zip(target, right, up, strict=True))

    pieces = []
    for index in range(count):
        ends = []
        for picture in (tiger, truth):
            # Spread both pictures over all the pieces; the spare ones have no size.
            slot = index * len(picture) // count
            spare = index > 0 and slot == (index - 1) * len(picture) // count
            ends.append((*picture[slot], spare))
        depth = dice.uniform(*DEPTH_RANGE)
        for across, rise, _, _ in ends:
            y = flat(across, rise)[1]
            if y < EYE_HEIGHT:
                depth = min(depth, (EYE_HEIGHT - FLOOR) / (EYE_HEIGHT - y))
        looks = [
            Look(
                position=tuple(
                    e + (p - e) * depth for e, p in zip(eye, flat(across, rise), strict=True)
                ),
                size=0.0 if spare else cell * depth,
                colour=COLOURS[key],
                glow=GLOW[key] * BRIGHTNESS[sector_id],
            )
            for across, rise, key, spare in ends
        ]
        tumble = (dice.uniform(-1, 1), dice.uniform(-1, 1), dice.uniform(-1, 1))
        pieces.append(Piece(tiger=looks[0], truth=looks[1], tumble=tumble))
    return pieces


def blend(piece: Piece, morph: float) -> Look:
    """The piece on its way from the tiger (0) to the truth (1)."""
    eased = morph * morph * (3.0 - 2.0 * morph)
    a, b = piece.tiger, piece.truth

    def mix(x: float, y: float) -> float:
        return x + (y - x) * eased

    return Look(
        position=tuple(mix(x, y) for x, y in zip(a.position, b.position, strict=True)),
        size=mix(a.size, b.size),
        colour=tuple(mix(x, y) for x, y in zip(a.colour, b.colour, strict=True)),
        glow=mix(a.glow, b.glow),
    )


def scatter(player: tuple[float, float], spot: tuple[float, float]) -> float:
    """0 when the player is on the spot, 1 once they have clearly stepped away."""
    offset = math.hypot(player[0] - spot[0], player[1] - spot[1])
    return max(0.0, min(1.0, (offset - 0.2) / 1.2))
