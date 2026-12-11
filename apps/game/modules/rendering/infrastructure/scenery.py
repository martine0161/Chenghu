"""Procedural night-market architecture baked into a few static vertex batches.

Pure numpy: it knows nothing about OpenGL. Every box lands in the batch that
shares its material, so the whole town costs a handful of draw calls.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass

import numpy as np

from .city_gate import DOOR_WIDTH, GATE_Z

# Two triangles per face, unit cube centred at the origin: (normal, 4 corners).
_FACES = (
    ((0, 0, 1), ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))),
    ((0, 0, -1), ((1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1))),
    ((-1, 0, 0), ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1))),
    ((1, 0, 0), ((1, -1, 1), (1, -1, -1), (1, 1, -1), (1, 1, 1))),
    ((0, 1, 0), ((-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1))),
    ((0, -1, 0), ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1))),
)
_QUAD_UV = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))


@dataclass(frozen=True)
class Material:
    color: tuple[float, float, float]
    emissive: float = 0.0
    texture: str | None = None


PLASTER = (
    Material((0.78, 0.66, 0.52), texture="wall"),
    Material((0.66, 0.42, 0.34), texture="wall"),
    Material((0.46, 0.54, 0.58), texture="wall"),
    Material((0.60, 0.56, 0.46), texture="wall"),
)
WOOD = Material((0.50, 0.32, 0.22), texture="wood")
DARK_WOOD = Material((0.24, 0.14, 0.09), texture="wood")
STONE = Material((0.42, 0.42, 0.46), texture="street")
ROOF = Material((0.17, 0.20, 0.27))
ROOF_TRIM = Material((0.30, 0.34, 0.42))
RED_LACQUER = Material((0.62, 0.11, 0.08), emissive=0.06)
GOLD = Material((0.95, 0.70, 0.25), emissive=0.35)
WINDOW_LIT = (
    Material((1.0, 0.72, 0.34), emissive=1.15),
    Material((1.0, 0.58, 0.28), emissive=0.80),
)
WINDOW_DARK = Material((0.10, 0.12, 0.20), emissive=0.05)
PINE = Material((0.08, 0.22, 0.16), emissive=0.10)
HILL = Material((0.10, 0.13, 0.24), emissive=0.12)
DAWN = Material((0.95, 0.60, 0.40), emissive=0.45)
CLOTH = (
    Material((0.70, 0.14, 0.12), emissive=0.12),
    Material((0.12, 0.38, 0.45), emissive=0.12),
    Material((0.78, 0.58, 0.16), emissive=0.12),
    Material((0.36, 0.17, 0.44), emissive=0.12),
)


class SceneryBuilder:
    """Accumulates transformed boxes grouped by material."""

    def __init__(self) -> None:
        self._rows: dict[Material, list[np.ndarray]] = {}

    def box(
        self,
        material: Material,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        *,
        yaw: float = 0.0,
        roll: float = 0.0,
    ) -> None:
        """Add a box. ``roll`` tilts around Z first, then ``yaw`` turns around Y."""
        half = np.array(size, dtype=np.float32) * 0.5
        cr, sr = math.cos(roll), math.sin(roll)
        cy, sy = math.cos(yaw), math.sin(yaw)
        rot_z = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]], dtype=np.float32)
        rot_y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float32)
        rot = rot_y @ rot_z
        out = np.empty((36, 8), dtype=np.float32)
        row = 0
        for normal, corners in _FACES:
            n = rot @ np.array(normal, dtype=np.float32)
            pts = [rot @ (np.array(c, dtype=np.float32) * half) for c in corners]
            # Repeat textures every ~2 m so large walls do not look stretched.
            du = float(np.linalg.norm(pts[1] - pts[0])) / 2.0
            dv = float(np.linalg.norm(pts[3] - pts[0])) / 2.0
            for i in (0, 1, 2, 0, 2, 3):
                u, v = _QUAD_UV[i]
                out[row, :3] = pts[i] + np.array(center, dtype=np.float32)
                out[row, 3:6] = n
                out[row, 6:] = (u * du, v * dv)
                row += 1
        self._rows.setdefault(material, []).append(out)

    def batches(self) -> list[tuple[Material, np.ndarray]]:
        return [(mat, np.concatenate(rows)) for mat, rows in self._rows.items()]


def _facade(b: SceneryBuilder, rng: np.random.Generator, x: float, z: float, width: float, inward: float) -> None:
    """One two-storey shop house whose front plane sits at ``x`` and faces ``inward`` (+1/-1)."""
    wall = PLASTER[int(rng.integers(len(PLASTER)))]
    ground_h = float(rng.uniform(2.9, 3.3))
    upper_h = float(rng.uniform(2.2, 3.2))
    depth = 3.0
    back = x - inward * depth * 0.5

    def front(offset: float) -> float:
        return x + inward * offset

    b.box(wall, (back, ground_h * 0.5, z), (depth, ground_h, width - 0.08))
    b.box(wall, (back - inward * 0.25, ground_h + upper_h * 0.5, z), (depth - 0.5, upper_h, width - 0.35))
    b.box(STONE, (front(0.08), 0.22, z), (0.18, 0.44, width - 0.05))

    # Door and ground-floor window.
    door_z = z + float(rng.choice((-1.0, 1.0))) * width * 0.24
    b.box(DARK_WOOD, (front(0.04), 1.1, door_z), (0.10, 2.2, 1.05))
    b.box(RED_LACQUER, (front(0.09), 2.36, door_z), (0.06, 0.22, 1.30))
    win_z = 2.0 * z - door_z
    pane = WINDOW_LIT[int(rng.integers(len(WINDOW_LIT)))]
    b.box(DARK_WOOD, (front(0.03), 1.60, win_z), (0.08, 1.36, 1.46))
    b.box(pane, (front(0.08), 1.60, win_z), (0.04, 1.16, 1.26))
    for k in (-0.32, 0.32):
        b.box(DARK_WOOD, (front(0.12), 1.60, win_z + k), (0.03, 1.16, 0.06))
    b.box(DARK_WOOD, (front(0.12), 1.60, win_z), (0.03, 0.06, 1.26))

    # Corner posts and tiled eave between storeys.
    for edge in (-1.0, 1.0):
        b.box(DARK_WOOD, (front(0.10), ground_h * 0.5, z + edge * (width * 0.5 - 0.12)), (0.18, ground_h, 0.18))
    tilt = -inward * 0.38
    b.box(ROOF, (front(0.42), ground_h + 0.02, z), (1.25, 0.13, width + 0.10), roll=tilt)
    b.box(ROOF_TRIM, (front(0.99), ground_h - 0.20, z), (0.12, 0.10, width + 0.14), roll=tilt)

    # Upper windows.
    for k in (-0.24, 0.24):
        lit = rng.random() < 0.6
        glass = WINDOW_LIT[int(rng.integers(len(WINDOW_LIT)))] if lit else WINDOW_DARK
        wy = ground_h + upper_h * 0.52
        b.box(DARK_WOOD, (front(-0.22), wy, z + k * width), (0.08, 1.12, 0.94))
        b.box(glass, (front(-0.17), wy, z + k * width), (0.04, 0.94, 0.76))
        b.box(DARK_WOOD, (front(-0.14), wy, z + k * width), (0.03, 0.94, 0.05))

    # Top roof with raised ridge.
    top = ground_h + upper_h
    b.box(ROOF, (front(-0.35), top + 0.22, z), (1.9, 0.18, width + 0.25), roll=tilt)
    b.box(ROOF, (back - inward * 0.7, top + 0.30, z), (1.9, 0.18, width + 0.25), roll=-tilt)
    b.box(ROOF_TRIM, (back, top + 0.60, z), (0.24, 0.24, width + 0.35))

    # Hanging cloth banner with a gold seal.
    if rng.random() < 0.65:
        cloth = CLOTH[int(rng.integers(len(CLOTH)))]
        bz = z + float(rng.uniform(-0.15, 0.15))
        b.box(DARK_WOOD, (front(0.55), ground_h - 0.42, bz), (0.90, 0.06, 0.06))
        b.box(cloth, (front(0.72), ground_h - 1.05, bz), (0.50, 1.15, 0.05))
        b.box(GOLD, (front(0.72), ground_h - 0.92, bz), (0.20, 0.20, 0.08))


PAIFANG_X = 4.7
PAIFANG_ZS = (15.5, -1.0, -14.5)


def _paifang(b: SceneryBuilder, z: float) -> None:
    """Tall open gate: the player walks under it without losing sight of the street."""
    for side in (-PAIFANG_X, PAIFANG_X):
        b.box(STONE, (side, 0.25, z), (0.80, 0.50, 0.80))
        b.box(RED_LACQUER, (side, 3.0, z), (0.42, 6.0, 0.42))
    b.box(RED_LACQUER, (0.0, 5.05, z), (10.4, 0.34, 0.30))
    b.box(RED_LACQUER, (0.0, 5.85, z), (10.9, 0.26, 0.28))
    b.box(DARK_WOOD, (0.0, 5.45, z), (2.6, 0.62, 0.20))
    for face in (-0.12, 0.12):
        for k in (-0.75, 0.0, 0.75):
            b.box(GOLD, (k, 5.45, z + face), (0.34, 0.34, 0.04))
    for side, tilt in ((-3.0, 0.14), (3.0, -0.14)):
        b.box(ROOF, (side, 6.35, z), (6.3, 0.20, 1.30), roll=tilt)
    b.box(ROOF_TRIM, (0.0, 6.85, z), (3.6, 0.24, 0.40))


def _city_wall(b: SceneryBuilder) -> None:
    """Stone wall with a gatehouse. The doors move, so the renderer draws them."""
    arch = DOOR_WIDTH
    for side in (-1.0, 1.0):
        b.box(STONE, (side * (arch + 3.8), 2.9, GATE_Z), (7.6, 5.8, 1.1))
        b.box(DARK_WOOD, (side * (arch + 0.22), 2.3, GATE_Z - 0.50), (0.36, 4.6, 0.36))
        for k in range(5):
            b.box(STONE, (side * (arch + 0.9 + k * 1.5), 6.1, GATE_Z), (0.75, 0.6, 1.1))
    b.box(STONE, (0.0, 5.25, GATE_Z), (2 * arch, 1.3, 1.1))
    # Name board over the arch, seen from the street.
    b.box(DARK_WOOD, (0.0, 5.25, GATE_Z - 0.62), (2.8, 0.85, 0.14))
    for k in (-0.8, 0.0, 0.8):
        b.box(GOLD, (k, 5.25, GATE_Z - 0.71), (0.42, 0.42, 0.04))
    # Two-tier roof of the watch tower.
    b.box(ROOF, (0.0, 6.05, GATE_Z), (7.4, 0.28, 2.4))
    b.box(RED_LACQUER, (0.0, 6.85, GATE_Z), (5.0, 1.35, 1.3))
    for k in (-1.5, 0.0, 1.5):
        b.box(WINDOW_LIT[0], (k, 6.85, GATE_Z - 0.68), (0.7, 0.7, 0.05))
    for side, tilt in ((-2.1, 0.16), (2.1, -0.16)):
        b.box(ROOF, (side, 7.75, GATE_Z), (4.4, 0.24, 2.4), roll=tilt)
    b.box(ROOF_TRIM, (0.0, 8.15, GATE_Z), (2.6, 0.22, 0.5))


def _road_outside(b: SceneryBuilder) -> None:
    """What waits beyond the wall: a lit road, trees, hills and the first light of day."""
    b.box(STONE, (0.0, 0.03, GATE_Z + 14.0), (4.2, 0.04, 27.0))
    for k in range(5):
        z = GATE_Z + 3.0 + k * 5.0
        for side in (-2.7, 2.7):
            b.box(DARK_WOOD, (side, 0.8, z), (0.14, 1.6, 0.14))
            b.box(WINDOW_LIT[0], (side, 1.75, z), (0.38, 0.46, 0.38))
    for k, x in enumerate((-8.5, 7.0, -6.0, 9.5, -11.0, 5.5)):
        z = GATE_Z + 5.0 + k * 3.6
        b.box(DARK_WOOD, (x, 1.0, z), (0.35, 2.0, 0.35))
        for level, width in enumerate((2.4, 1.7, 1.0)):
            b.box(PINE, (x, 2.1 + level * 0.8, z), (width, 0.8, width), yaw=0.5 * level)
    for x, size in ((-17.0, 15.0), (-7.0, 11.0), (0.0, 8.0), (8.0, 12.0), (19.0, 17.0)):
        b.box(HILL, (x, -1.0, GATE_Z + 34.0), (size, size, 1.0), roll=math.pi / 4)
    b.box(DAWN, (0.0, 0.8, GATE_Z + 38.0), (60.0, 1.6, 0.4))


GARLAND_ROWS = (11.0, 3.0, -4.5, -11.0, -18.0, -22.5)
POLE_X, POLE_TOP, ROPE_SAG = 5.4, 5.6, 0.75


def rope_points(segments: int = 12) -> list[tuple[float, float]]:
    """(x, y) samples of the sagging rope between two poles."""
    points = []
    for i in range(segments + 1):
        t = i / segments
        y = POLE_TOP - ROPE_SAG * (1.0 - (2.0 * t - 1.0) ** 2)
        points.append((-POLE_X + 2.0 * POLE_X * t, y))
    return points


def _garland_support(b: SceneryBuilder, z: float) -> None:
    for side in (-POLE_X, POLE_X):
        b.box(DARK_WOOD, (side, POLE_TOP * 0.5, z), (0.16, POLE_TOP, 0.16))
    for (x0, y0), (x1, y1) in itertools.pairwise(rope_points()):
        center = ((x0 + x1) * 0.5, (y0 + y1) * 0.5, z)
        size = (math.hypot(x1 - x0, y1 - y0), 0.035, 0.035)
        b.box(DARK_WOOD, center, size, roll=math.atan2(y1 - y0, x1 - x0))


def build_town(seed: int = 7) -> list[tuple[Material, np.ndarray]]:
    """Street facades on both sides, closing walls, a back skyline and three gates."""
    rng = np.random.default_rng(seed)
    b = SceneryBuilder()

    z = 28.0
    while z > -40.0:
        width = float(rng.uniform(3.6, 4.8))
        for side in (-1.0, 1.0):
            _facade(b, rng, side * float(rng.uniform(9.3, 9.8)), z - width * 0.5, width, -side)
        z -= width

    # Back skyline: darker towers behind the first row fill every sight line.
    for side in (-1.0, 1.0):
        sz = 34.0
        while sz > -58.0:
            h = float(rng.uniform(6.0, 11.0))
            sx = side * float(rng.uniform(15.0, 19.0))
            b.box(PLASTER[2], (sx, h * 0.5, sz), (4.5, h, 5.2))
            b.box(ROOF, (sx, h + 0.15, sz), (5.6, 0.30, 6.0))
            for k in range(2):
                if rng.random() < 0.7:
                    b.box(WINDOW_LIT[1], (sx - side * 2.28, h * 0.55 + k * 1.4, sz + float(rng.uniform(-1.6, 1.6))), (0.05, 0.6, 0.5))
            sz -= 6.0

    # Close both ends of the street. The north wall leaves the exit gate visible.
    for end_z, depth_sign in ((27.5, 1.0), (-42.0, -1.0)):
        for k in range(-3, 4):
            h = float(rng.uniform(4.0, 6.5))
            if (end_z < 0 and k == 0) or (end_z > 0 and abs(k) <= 1):
                continue
            cx = k * 3.9
            b.box(PLASTER[int(rng.integers(len(PLASTER)))], (cx, h * 0.5, end_z + depth_sign * 1.5), (3.85, h, 2.8))
            b.box(ROOF, (cx, h + 0.20, end_z + depth_sign * 1.2), (4.2, 0.30, 3.8))
            b.box(WINDOW_LIT[0], (cx, 2.0, end_z + depth_sign * 0.08), (1.2, 1.0, 0.05))
            b.box(DARK_WOOD, (cx, 2.0, end_z + depth_sign * 0.04), (1.4, 1.2, 0.05))

    _city_wall(b)
    _road_outside(b)
    for gate_z in PAIFANG_ZS:
        _paifang(b, gate_z)
    for row_z in GARLAND_ROWS:
        _garland_support(b, row_z)
    return b.batches()
