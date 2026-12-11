"""Scattered shards that make a picture from exactly one angle.

Each shard belongs to a flat picture drawn around a real object. It is pushed
towards the viewer along the line from their eye, and scaled by the same factor:
from that eye nothing changes, from anywhere else it falls apart.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable
from dataclasses import dataclass

from .illusion_art import BACKDROP, PAINT, PICTURES, Point, Shape

EYE_HEIGHT = 1.7
# How far along the way from the eye to the picture each layer floats. Higher
# layers are always nearer, so they stay on top.
LAYER_DEPTH = ((0.84, 0.97), (0.77, 0.81), (0.71, 0.74))
# Shards never sink below this.
FLOOR = 0.02
# Longest side of a shard, as a share of the distance to the picture.
SHARD_SIDE = 0.075

Vector = tuple[float, float, float]
Triangle = tuple[Point, Point, Point]


@dataclass(frozen=True)
class Shard:
    """A triangle: its centre in the world and its corners around that centre."""

    centre: Vector
    corners: tuple[Vector, Vector, Vector]
    colour: Vector
    glow: float
    tumble: Vector


@dataclass(frozen=True)
class Illusion:
    tiger: tuple[Shard, ...]
    truth: tuple[Shard, ...]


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


def projector(spot: tuple[float, float], target: Vector) -> Callable[[Vector], Point]:
    """Where a point of the world is seen on the picture plane through `target`."""
    right, up, forward = viewing_basis(spot, target)
    eye = (spot[0], EYE_HEIGHT, spot[1])
    reach = math.dist(eye, target)

    def project(point: Vector) -> Point:
        ray = [p - e for p, e in zip(point, eye, strict=True)]
        scale = reach / sum(a * b for a, b in zip(ray, forward, strict=True))
        return tuple(
            scale * sum(a * b for a, b in zip(ray, axis, strict=True)) for axis in (right, up)
        )

    return project


def split(triangle: Triangle, side: float) -> list[Triangle]:
    """Cut a triangle across its longest edge until every edge is short enough."""
    length, i = max((math.dist(triangle[i], triangle[(i + 1) % 3]), i) for i in range(3))
    if length <= side:
        return [triangle]
    a, b, c = triangle[i], triangle[(i + 1) % 3], triangle[(i + 2) % 3]
    middle = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    return split((a, middle, c), side) + split((middle, b, c), side)


def build_illusion(
    sector_id: str, spot: tuple[float, float], target: Vector, clue: tuple[float, float]
) -> Illusion:
    """Both pictures of one scene, as seen from `spot` looking at `target`."""
    project = projector(spot, target)
    right, up, _ = viewing_basis(spot, target)
    eye = (spot[0], EYE_HEIGHT, spot[1])
    side = SHARD_SIDE * math.dist(eye, target)
    # Same shards every match, so the pictures can be checked.
    dice = random.Random(sector_id)

    def on_plane(point: Point) -> Vector:
        return tuple(
            t + r * point[0] + u * point[1] for t, r, u in zip(target, right, up, strict=True)
        )

    def shards(shapes: list[Shape]) -> tuple[Shard, ...]:
        cut = []
        for shape in shapes:
            first = shape.points[0]
            for b, c in zip(shape.points[1:], shape.points[2:], strict=False):
                for triangle in split((first, b, c), side):
                    depth = dice.uniform(*LAYER_DEPTH[shape.layer])
                    tumble = (dice.uniform(-1, 1), dice.uniform(-1, 1), dice.uniform(-1, 1))
                    cut.append((shape.paint, [on_plane(p) for p in triangle], depth, tumble))
        # If anything would go underground or behind its wall, the whole picture
        # comes nearer, so the layers keep their order.
        nearer = 1.0
        backdrop = BACKDROP.get(sector_id)
        for _, flat, depth, _ in cut:
            for corner in flat:
                if corner[1] < EYE_HEIGHT:
                    deepest = (EYE_HEIGHT - FLOOR) / (EYE_HEIGHT - corner[1])
                    nearer = min(nearer, deepest / depth)
                if backdrop is not None and corner[2] < backdrop:
                    deepest = (backdrop - eye[2]) / (corner[2] - eye[2])
                    nearer = min(nearer, deepest / depth)
        built = []
        for paint, flat, depth, tumble in cut:
            corners = [
                tuple(e + (p - e) * depth * nearer for e, p in zip(eye, corner, strict=True))
                for corner in flat
            ]
            centre = tuple(sum(axis) / 3 for axis in zip(*corners, strict=True))
            local = tuple(
                tuple(c - m for c, m in zip(corner, centre, strict=True)) for corner in corners
            )
            colour, glow = PAINT[paint]
            built.append(Shard(centre, local, colour, glow, tumble))
        # Left to right, so each shard travels a short way when the picture changes.
        return tuple(sorted(built, key=lambda s: project(s.centre)[0]))

    tiger, truth = PICTURES[sector_id]
    return Illusion(
        tiger=shards(tiger(clue, project)),
        truth=shards(truth(clue, project)) if truth else (),
    )


def transition(illusion: Illusion, morph: float) -> list[tuple[bool, int, Vector, float]]:
    """(is truth, index, centre, size) of every shard on screen at this moment.

    The tiger shards fly to the places of the truth and vanish while the truth
    grows. With no second picture they simply fall to the ground.
    """
    clamped = max(0.0, min(1.0, morph))
    t = clamped * clamped * (3.0 - 2.0 * clamped)

    def mix(a: Vector, b: Vector) -> Vector:
        return tuple(x + (y - x) * t for x, y in zip(a, b, strict=True))

    tiger, truth = illusion.tiger, illusion.truth
    shown = []
    if t < 1.0:
        for index, shard in enumerate(tiger):
            goal = (
                truth[index * len(truth) // len(tiger)].centre
                if truth
                else (shard.centre[0], FLOOR, shard.centre[2])
            )
            shown.append((False, index, mix(shard.centre, goal), 1.0 - t))
    if t > 0.0:
        for index, shard in enumerate(truth):
            source = tiger[index * len(tiger) // len(truth)].centre
            shown.append((True, index, mix(source, shard.centre), t))
    return shown


def scatter(player: tuple[float, float], spot: tuple[float, float]) -> float:
    """0 when the player is on the spot, 1 once they have clearly stepped away."""
    offset = math.hypot(player[0] - spot[0], player[1] - spot[1])
    return max(0.0, min(1.0, (offset - 0.2) / 1.2))
