"""Clothing that tells the story characters apart, since they share two meshes.

Each character gets its own robe colour (dyed in the shader) and a hat built as a
surface of revolution. Pieces live in the character's space: y is up, +z is the face.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass

import numpy as np

Color = tuple[float, float, float, float]
Profile = tuple[tuple[float, float], ...]

# (radius, height) pairs, from the base up, of unit shapes one wide and one tall.
SHAPES: dict[str, Profile] = {
    "dome": ((0.5, 0.0), (0.48, 0.35), (0.38, 0.70), (0.21, 0.92), (0.0, 1.0)),
    "cone": ((0.5, 0.0), (0.47, 0.10), (0.22, 0.55), (0.10, 0.92), (0.0, 1.0)),
    "cap": ((0.46, 0.0), (0.50, 0.25), (0.50, 0.85), (0.40, 1.0), (0.0, 1.0)),
}


def lathe_vertices(profile: Profile, segments: int = 24) -> np.ndarray:
    """Spin a profile around the y axis. Rows are position, normal and uv."""
    rows: list[tuple[float, ...]] = []
    for (r0, y0), (r1, y1) in itertools.pairwise(profile):
        # The normal of a profile segment is perpendicular to it, pointing outwards.
        nr, ny = y1 - y0, r0 - r1
        length = math.hypot(nr, ny) or 1.0
        nr, ny = nr / length, ny / length
        for s in range(segments):
            a0, a1 = (math.tau * i / segments for i in (s, s + 1))
            corners = [(r0, y0, a0), (r0, y0, a1), (r1, y1, a1), (r1, y1, a0)]
            for i in (0, 1, 2, 0, 2, 3):
                r, y, a = corners[i]
                rows.append(
                    (r * math.sin(a), y, r * math.cos(a), nr * math.sin(a), ny, nr * math.cos(a), a, y)
                )
    return np.asarray(rows, dtype=np.float32)


@dataclass(frozen=True)
class Piece:
    shape: str
    position: tuple[float, float, float]
    size: tuple[float, float, float]
    color: Color
    pitch: float = 0.0


@dataclass(frozen=True)
class Costume:
    # Robe colour and how strongly it replaces the texture (0 keeps the model as is).
    dye: Color = (1.0, 1.0, 1.0, 0.0)
    # Height of the neck in the mesh: everything below is clothing.
    neck: float = 1.5
    # How far from the centre the hands start: skin past this keeps its colour.
    wrist: float = 9.0
    scale: float = 1.0
    pieces: tuple[Piece, ...] = ()


ROSE: Color = (0.86, 0.12, 0.34, 1.0)
ORANGE: Color = (0.98, 0.55, 0.08, 1.0)
STRAW: Color = (0.55, 0.40, 0.14, 1.0)
BAND: Color = (0.35, 0.18, 0.08, 1.0)
BLACK: Color = (0.05, 0.04, 0.06, 1.0)
GOLD: Color = (0.95, 0.75, 0.22, 1.0)

COSTUMES: dict[str, Costume] = {
    # The silk seller: rose robe and a silk headscarf with an orange knot.
    "prejudice": Costume(
        dye=(0.86, 0.14, 0.36, 0.82),
        neck=1.55,
        wrist=0.60,
        pieces=(
            Piece("dome", (0.0, 1.785, -0.025), (0.31, 0.19, 0.33), ROSE, pitch=0.12),
            Piece("cap", (0.0, 1.80, -0.022), (0.315, 0.028, 0.335), ORANGE, pitch=0.12),
            # The tail of the scarf falls behind the head.
            Piece("dome", (0.0, 1.55, -0.13), (0.24, 0.32, 0.13), ROSE),
        ),
    ),
    # The boy: shorter, blue clothes and a straw hat.
    "gossip": Costume(
        dye=(0.12, 0.38, 0.88, 0.78),
        neck=1.40,
        wrist=0.47,
        scale=0.80,
        pieces=(
            Piece("cone", (0.0, 1.755, -0.01), (0.52, 0.19, 0.52), STRAW, pitch=0.08),
            Piece("cap", (0.0, 1.795, -0.008), (0.325, 0.04, 0.325), BAND, pitch=0.08),
        ),
    ),
    # The magistrate: purple official robe and the winged cap with a gold badge.
    "condemnation": Costume(
        dye=(0.40, 0.10, 0.62, 0.80),
        neck=1.55,
        wrist=0.60,
        scale=1.08,
        pieces=(
            Piece("cap", (0.0, 1.84, -0.02), (0.29, 0.17, 0.29), BLACK),
            Piece("dome", (-0.27, 1.87, -0.10), (0.30, 0.045, 0.09), BLACK),
            Piece("dome", (0.27, 1.87, -0.10), (0.30, 0.045, 0.09), BLACK),
            Piece("dome", (0.0, 1.87, 0.125), (0.07, 0.07, 0.04), GOLD),
        ),
    ),
    "friend": Costume(),
}
