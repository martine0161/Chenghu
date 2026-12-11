"""What each witness thinks they saw, drawn around the real object of the scene.

Every picture is a list of flat convex shapes on the viewer's picture plane,
measured from the real object as seen from the right spot: the edges of the
cloth, each paw print on the ground, the wrist of the shadow on the wall. The
object stays where it is and the shapes only add what is missing.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable
from dataclasses import dataclass

from .claw_shadow import WALL_Z, WRIST, fingertips
from .clue_props import BRANCH_TIPS, CLOTH_CORNERS, PAW_PRINTS, prop_to_world

Point = tuple[float, float]
World = tuple[float, float, float]
Project = Callable[[World], Point]

# Colour and how brightly it shines. Too much and the bloom washes the details out.
PAINT: dict[str, tuple[World, float]] = {
    "orange": ((0.95, 0.30, 0.01), 0.34),
    "stripe": ((0.05, 0.02, 0.01), 0.0),
    "white": ((0.92, 0.86, 0.72), 0.32),
    "eye": ((1.00, 0.85, 0.05), 1.5),
    "nose": ((0.35, 0.05, 0.06), 0.1),
    "tan": ((0.50, 0.28, 0.11), 0.22),
    "brown": ((0.16, 0.07, 0.03), 0.05),
    "shadow": ((0.04, 0.015, 0.035), 0.0),
    "ember": ((0.75, 0.22, 0.02), 0.55),
    "light": ((1.00, 0.72, 0.30), 1.1),
}


@dataclass(frozen=True)
class Shape:
    """A convex polygon. Higher layers are seen on top of lower ones."""

    paint: str
    points: tuple[Point, ...]
    layer: int = 0


def oval(paint: str, x: float, y: float, rx: float, ry: float, layer: int = 0) -> Shape:
    turn = 2 * math.pi / 12
    points = tuple((x + math.cos(i * turn) * rx, y + math.sin(i * turn) * ry) for i in range(12))
    return Shape(paint, points, layer)


def poly(paint: str, *points: Point, layer: int = 0) -> Shape:
    return Shape(paint, points, layer)


def limb(paint: str, start: Point, end: Point, wide: float, narrow: float, layer: int = 0) -> Shape:
    """A tapered bar from `start` to `end`."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length
    return poly(
        paint,
        (start[0] + nx * wide / 2, start[1] + ny * wide / 2),
        (end[0] + nx * narrow / 2, end[1] + ny * narrow / 2),
        (end[0] - nx * narrow / 2, end[1] - ny * narrow / 2),
        (start[0] - nx * wide / 2, start[1] - ny * wide / 2),
        layer=layer,
    )


def cloth_outline(clue: Point, project: Project) -> tuple[Point, Point, Point, Point]:
    """Top left, top right, bottom right and bottom left of the hanging cloth."""
    return tuple(project(prop_to_world(corner, clue)) for corner in CLOTH_CORNERS)


def paw_print_points(clue: Point, project: Project) -> list[Point]:
    """Where each print is seen, from left to right."""
    return sorted(project(prop_to_world(spot, clue)) for spot in PAW_PRINTS)


def silk_tiger(clue: Point, project: Project) -> list[Shape]:
    """A tiger sitting behind its own stripes: the cloth is its chest."""
    tl, tr, br, bl = cloth_outline(clue, project)
    cx = (tl[0] + tr[0] + br[0] + bl[0]) / 4
    top, bottom = (tl[1] + tr[1]) / 2, (bl[1] + br[1]) / 2
    u, h = tr[0] - tl[0], top - bottom

    def at(x: float, y: float) -> Point:
        """Cloth widths from its middle, and above its top edge."""
        return cx + x * u, top + y * u

    shapes = [
        # Head, resting exactly on the top edge of the cloth.
        oval("orange", *at(0.0, 0.80), 1.15 * u, 0.80 * u),
        oval("white", *at(0.0, 0.40), 0.58 * u, 0.36 * u, layer=1),
        poly("nose", at(-0.17, 0.62), at(0.17, 0.62), at(0.0, 0.44), layer=2),
        poly("stripe", at(-0.03, 0.44), at(0.03, 0.44), at(0.02, 0.18), at(-0.02, 0.18), layer=2),
        poly("stripe", at(-0.10, 1.58), at(0.10, 1.58), at(0.0, 1.12), layer=1),
        poly("stripe", at(-0.48, 1.50), at(-0.30, 1.56), at(-0.24, 1.18), layer=1),
        poly("stripe", at(0.30, 1.56), at(0.48, 1.50), at(0.24, 1.18), layer=1),
    ]
    for side, corner, foot in ((-1.0, tl, bl), (1.0, tr, br)):
        shapes += [
            poly("orange", at(side * 0.42, 1.38), at(side * 1.05, 1.95), at(side * 1.10, 1.12)),
            poly("stripe", at(side * 0.65, 1.46), at(side * 0.96, 1.74), at(side * 0.97, 1.34), layer=1),
            oval("eye", *at(side * 0.46, 0.96), 0.23 * u, 0.15 * u, layer=1),
            oval("stripe", *at(side * 0.46, 0.96), 0.055 * u, 0.13 * u, layer=2),
            poly("stripe", at(side * 1.12, 0.92), at(side * 0.74, 0.70), at(side * 1.08, 0.66), layer=1),
            poly("stripe", at(side * 1.04, 0.48), at(side * 0.70, 0.40), at(side * 0.94, 0.28), layer=1),
            # Flanks whose inner edge is the edge of the cloth.
            poly(
                "orange",
                corner,
                (cx + side * 0.95 * u, bottom + 0.78 * h),
                (cx + side * 1.40 * u, bottom + 0.34 * h),
                (cx + side * 1.25 * u, bottom),
                foot,
            ),
            poly(
                "stripe",
                (cx + side * 1.34 * u, bottom + 0.45 * h),
                (cx + side * 0.72 * u, bottom + 0.44 * h),
                (cx + side * 1.38 * u, bottom + 0.30 * h),
                layer=1,
            ),
            poly(
                "stripe",
                (cx + side * 1.06 * u, bottom + 0.70 * h),
                (cx + side * 0.60 * u, bottom + 0.66 * h),
                (cx + side * 1.14 * u, bottom + 0.58 * h),
                layer=1,
            ),
            oval("white", cx + side * 0.78 * u, bottom, 0.42 * u, 0.19 * u, layer=2),
        ]
    # The tail curls out to the right.
    joints = [(1.20, 0.10), (1.80, 0.14), (2.20, 0.34), (2.34, 0.66), (2.16, 0.94)]
    for index, (a, b) in enumerate(itertools.pairwise(joints)):
        shapes.append(
            limb(
                "stripe" if index % 2 else "orange",
                (cx + a[0] * u, bottom + a[1] * h),
                (cx + b[0] * u, bottom + b[1] * h),
                0.30 * u,
                0.27 * u,
            )
        )
    return shapes


def walking_tiger(clue: Point, project: Project) -> list[Shape]:
    """A tiger with one paw on each print."""
    prints = paw_print_points(clue, project)
    left, right = prints[0][0], prints[-1][0]
    middle, half = (left + right) / 2, (right - left) / 2
    belly = max(y for _, y in prints) + 0.38
    back = belly + 0.56
    shapes = [
        oval("orange", middle, belly + 0.28, half + 0.16, 0.31),
        oval("white", middle, belly + 0.07, half * 0.45, 0.07, layer=1),
        oval("orange", left - 0.30, back + 0.02, 0.33, 0.29),
        oval("white", left - 0.43, back - 0.11, 0.18, 0.12, layer=1),
        oval("nose", left - 0.55, back - 0.05, 0.055, 0.04, layer=2),
        oval("eye", left - 0.42, back + 0.09, 0.07, 0.05, layer=1),
        oval("eye", left - 0.19, back + 0.09, 0.07, 0.05, layer=1),
        oval("stripe", left - 0.42, back + 0.09, 0.018, 0.045, layer=2),
        oval("stripe", left - 0.19, back + 0.09, 0.018, 0.045, layer=2),
        poly("orange", (left - 0.56, back + 0.22), (left - 0.50, back + 0.47), (left - 0.34, back + 0.28)),
        poly("orange", (left - 0.22, back + 0.28), (left - 0.05, back + 0.46), (left - 0.03, back + 0.20)),
    ]
    for step in range(5):
        x = left + (right - left) * (0.12 + 0.19 * step)
        shapes.append(poly("stripe", (x - 0.05, back + 0.02), (x + 0.07, back + 0.01), (x, belly + 0.22), layer=1))
    for x, y in prints:
        hip = (x + (middle - x) * 0.18, belly + 0.18)
        shapes += [
            limb("orange", hip, (x, y + 0.07), 0.25, 0.13),
            limb("stripe", (x - 0.09, y + 0.26), (x + 0.09, y + 0.28), 0.04, 0.02, layer=1),
            # The bottom of the paw is the print itself.
            oval("white", x, y + 0.06, 0.13, 0.06, layer=2),
        ]
    tail = [(right + 0.10, back - 0.20), (right + 0.45, back - 0.12), (right + 0.62, back + 0.14), (right + 0.52, back + 0.40)]
    for index, (a, b) in enumerate(itertools.pairwise(tail)):
        shapes.append(limb("stripe" if index == 1 else "orange", a, b, 0.13, 0.11))
    return shapes


def little_dog(clue: Point, project: Project) -> list[Shape]:
    """What made those prints: a small dog standing on them."""
    prints = paw_print_points(clue, project)
    left, right = prints[0][0], prints[-1][0]
    belly = max(y for _, y in prints) + 0.24
    chest, rump = (left + 0.18, belly + 0.19), (right - 0.14, belly + 0.15)
    head = (left - 0.02, belly + 0.52)
    shapes = [
        # A deep chest, a smaller rump and the back between them.
        oval("tan", *chest, 0.23, 0.22),
        oval("tan", *rump, 0.18, 0.18),
        limb("tan", chest, rump, 0.34, 0.27),
        limb("tan", (chest[0] - 0.04, chest[1] + 0.08), head, 0.22, 0.17),
        oval("tan", *head, 0.19, 0.17),
        oval("tan", head[0] - 0.19, head[1] - 0.06, 0.13, 0.08),
        oval("white", chest[0] - 0.08, chest[1] - 0.07, 0.11, 0.13, layer=1),
        limb("nose", (head[0] + 0.02, head[1] - 0.17), (head[0] + 0.19, head[1] - 0.12), 0.06, 0.06, layer=1),
        oval("stripe", head[0] - 0.31, head[1] - 0.04, 0.045, 0.038, layer=2),
        oval("stripe", head[0] - 0.05, head[1] + 0.04, 0.03, 0.032, layer=2),
        # A floppy ear and a tail up: unmistakably a dog.
        poly(
            "brown",
            (head[0] + 0.04, head[1] + 0.15),
            (head[0] + 0.21, head[1] + 0.06),
            (head[0] + 0.17, head[1] - 0.22),
            (head[0] + 0.07, head[1] - 0.12),
            layer=2,
        ),
        limb("tan", (rump[0] + 0.10, rump[1] + 0.08), (rump[0] + 0.30, rump[1] + 0.42), 0.09, 0.04),
    ]
    for x, y in prints:
        hip = chest if x < (left + right) / 2 else rump
        shapes += [
            limb("tan", (x + (hip[0] - x) * 0.45, hip[1] - 0.08), (x, y + 0.05), 0.12, 0.07),
            oval("brown", x, y + 0.045, 0.085, 0.045, layer=2),
        ]
    return shapes


def _on_wall(project: Project, paint: str, *points: Point, layer: int = 0) -> Shape:
    return Shape(paint, tuple(project((x, y, WALL_Z + 0.2)) for x, y in points), layer)


def shadow_tiger(clue: Point, project: Project) -> list[Shape]:
    """The rest of the beast the claw shadow seems to belong to."""
    del clue  # measured on the wall, from the wrist of the shadow
    wx, wy = WRIST

    def wall(paint: str, *points: Point, layer: int = 0) -> Shape:
        return _on_wall(project, paint, *points, layer=layer)

    def patch(paint: str, x: float, y: float, rx: float, ry: float, layer: int = 0) -> Shape:
        return wall(paint, *oval(paint, x, y, rx, ry).points, layer=layer)

    def bar(
        paint: str, start: Point, end: Point, wide: float, narrow: float, layer: int = 0
    ) -> Shape:
        return wall(paint, *limb(paint, start, end, wide, narrow).points, layer=layer)

    elbow, shoulder, hip = (-2.75, 0.95), (-0.95, 2.05), (0.55, 1.05)
    shapes = [
        # The arm starts exactly where the shadow of the paw ends.
        wall("shadow", (wx - 0.34, wy + 0.16), (wx + 0.34, wy - 0.16), (-2.45, 0.80), (-3.05, 0.78)),
        bar("shadow", elbow, shoulder, 0.55, 0.95),
        # Reared up on its hind legs: chest, haunch and the long back between them.
        patch("shadow", *shoulder, 0.80, 0.80),
        patch("shadow", *hip, 0.95, 0.78),
        bar("shadow", shoulder, hip, 1.30, 1.30),
        bar("shadow", (0.30, 0.85), (-0.45, 0.20), 0.62, 0.36),
        patch("shadow", -0.68, 0.18, 0.42, 0.17),
        bar("shadow", (1.00, 0.80), (1.25, 0.20), 0.60, 0.36),
        patch("shadow", 1.06, 0.18, 0.46, 0.17),
        # A big head, turned to look at whoever is watching.
        patch("shadow", -0.15, 3.40, 0.95, 0.85),
        wall("shadow", (-1.02, 3.78), (-0.98, 4.72), (-0.38, 4.15)),
        wall("shadow", (0.10, 4.15), (0.72, 4.70), (0.74, 3.74)),
        wall("ember", (-0.88, 4.00), (-0.86, 4.42), (-0.60, 4.16), layer=1),
        wall("ember", (0.34, 4.16), (0.60, 4.40), (0.60, 3.98), layer=1),
        patch("eye", -0.52, 3.55, 0.23, 0.14, layer=1),
        patch("eye", 0.26, 3.55, 0.23, 0.14, layer=1),
        patch("stripe", -0.52, 3.55, 0.05, 0.13, layer=2),
        patch("stripe", 0.26, 3.55, 0.05, 0.13, layer=2),
        # Open mouth with two fangs.
        wall("ember", (-0.55, 3.08), (0.29, 3.08), (-0.13, 2.66), layer=1),
        wall("light", (-0.42, 3.08), (-0.26, 3.08), (-0.34, 2.82), layer=2),
        wall("light", (0.00, 3.08), (0.16, 3.08), (0.08, 2.82), layer=2),
        wall("ember", (-0.23, 4.20), (-0.03, 4.20), (-0.13, 3.82), layer=1),
        wall("ember", (-1.06, 3.30), (-0.66, 3.18), (-1.04, 3.12), layer=1),
        wall("ember", (0.40, 3.18), (0.80, 3.30), (0.78, 3.12), layer=1),
    ]
    # Stripes across the back, which is what makes a shadow a tiger.
    for t in (0.08, 0.33, 0.58, 0.83):
        x = shoulder[0] + (hip[0] - shoulder[0]) * t + 0.38
        y = shoulder[1] + (hip[1] - shoulder[1]) * t + 0.55
        shapes.append(bar("ember", (x, y), (x - 0.45, y - 0.62), 0.22, 0.03, layer=1))
    tail = [(1.35, 1.10), (2.20, 1.05), (2.75, 1.55), (2.70, 2.30), (2.25, 2.65)]
    for index, (a, b) in enumerate(itertools.pairwise(tail)):
        shapes.append(bar("ember" if index % 2 else "shadow", a, b, 0.34, 0.28))
    return shapes


def branch_light(clue: Point, project: Project) -> list[Shape]:
    """Rays from the twigs to the claws: the shadow is the branch."""
    shapes = []
    for twig, (x, y) in zip(BRANCH_TIPS, fingertips(0.0), strict=True):
        start = project(prop_to_world(twig, clue))
        end = project((x, y, WALL_Z + 0.2))
        shapes.append(limb("light", start, end, 0.05, 0.025))
        shapes.append(oval("light", *start, 0.09, 0.09, layer=1))
    return shapes


Builder = Callable[[Point, Project], list[Shape]]

# Pictures painted on something solid: no shard may end up behind it (a z plane).
BACKDROP = {"condemnation": WALL_Z + 0.2}

# (what the witness saw, what was really there; None: nothing but the object itself)
PICTURES: dict[str, tuple[Builder, Builder | None]] = {
    "prejudice": (silk_tiger, None),
    "gossip": (walking_tiger, little_dog),
    "condemnation": (shadow_tiger, branch_light),
}
