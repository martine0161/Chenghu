"""The six story objects, one real clue and one decoy per scene, built from boxes.

Each is authored around the origin and fits on the ground next to its scene.
"""

from __future__ import annotations

import math

import numpy as np

from .scenery import DARK_WOOD, STONE, WOOD, Material, SceneryBuilder

ORANGE_SILK = Material((1.0, 0.30, 0.0), emissive=0.05)
BLACK_DYE = Material((0.06, 0.04, 0.04))
IRON = Material((0.55, 0.57, 0.62), emissive=0.08)
LEATHER = Material((0.42, 0.24, 0.12), texture="wood")
COIN = Material((1.0, 0.80, 0.25), emissive=0.45)
SPICE = Material((0.75, 0.20, 0.08), emissive=0.10)
MUD = Material((0.13, 0.08, 0.05))
CERAMIC = Material((0.55, 0.72, 0.75), emissive=0.06)
CLAY = Material((0.62, 0.36, 0.22))
BARK = Material((0.30, 0.18, 0.09))
PINE = Material((0.10, 0.34, 0.16), emissive=0.10)
FLAME = Material((1.0, 0.75, 0.30), emissive=1.3)

Batches = list[tuple[Material, np.ndarray]]

# How every object stands in the street: bigger than authored, turned to the middle.
PROP_SCALE = 1.2
PROP_TURN = 0.35
# Front corners of the hanging cloth: top left, top right, bottom right, bottom left.
CLOTH_CORNERS = ((-0.23, 1.24, 0.205), (0.23, 1.24, 0.205), (0.16, 0.40, 0.205), (-0.16, 0.40, 0.205))
# Middle of each of the four paw prints.
PAW_PRINTS = tuple(((step % 2) * 0.34 - 0.17, 0.02, 0.68 - step * 0.45) for step in range(4))
# (height where it leaves the trunk, length, tilt) of the four twisted fingers.
BRANCHES = ((1.15, 0.85, 0.55), (1.40, 0.70, 0.28), (1.60, 0.60, -0.05), (0.92, 0.65, 0.80))
# Their tips, from the one pointing highest to the lowest.
BRANCH_TIPS = tuple(
    sorted(
        (
            (0.20 - math.cos(roll) * length, y + math.sin(roll) * length, i * 0.03)
            for i, (y, length, roll) in enumerate(BRANCHES)
        ),
        key=lambda tip: -tip[1],
    )
)


def prop_to_world(
    point: tuple[float, float, float], clue: tuple[float, float]
) -> tuple[float, float, float]:
    """Where a point of an object ends up once it stands at `clue` (x, z)."""
    turn = PROP_TURN if clue[0] < 0 else -PROP_TURN
    x, y, z = (axis * PROP_SCALE for axis in point)
    return (
        clue[0] + x * math.cos(turn) + z * math.sin(turn),
        y,
        clue[1] - x * math.sin(turn) + z * math.cos(turn),
    )


def _silk_on_nail() -> Batches:
    b = SceneryBuilder()
    b.box(DARK_WOOD, (0.0, 0.65, 0.0), (0.16, 1.3, 0.16))
    b.box(IRON, (0.0, 1.22, 0.13), (0.05, 0.05, 0.14))
    # A torn strip of cloth with tiger-like stripes, hanging from the nail.
    for i in range(7):
        y = 1.18 - i * 0.12
        x = math.sin(i * 0.9) * 0.05
        cloth = BLACK_DYE if i % 2 else ORANGE_SILK
        b.box(cloth, (x, y, 0.19), (0.46 - i * 0.025, 0.12, 0.03), roll=math.sin(i * 1.3) * 0.12)
    return b.batches()


def _foreigner_bag() -> Batches:
    b = SceneryBuilder()
    b.box(LEATHER, (0.0, 0.28, 0.0), (0.72, 0.52, 0.46))
    b.box(DARK_WOOD, (0.0, 0.56, 0.0), (0.76, 0.08, 0.50))
    b.box(DARK_WOOD, (0.0, 0.72, 0.0), (0.40, 0.06, 0.06))
    for side in (-0.19, 0.19):
        b.box(DARK_WOOD, (side, 0.64, 0.0), (0.05, 0.14, 0.06))
    for i, (x, z) in enumerate(((0.52, 0.18), (0.60, -0.05), (0.48, -0.24), (0.66, 0.22))):
        b.box(COIN, (x, 0.02 + i * 0.004, z), (0.11, 0.025, 0.11), yaw=i * 0.7)
    for x in (-0.55, -0.72):
        b.box(SPICE, (x, 0.10, 0.12), (0.15, 0.20, 0.15), yaw=x)
    return b.batches()


def _paw_prints() -> Batches:
    b = SceneryBuilder()
    # A trail of small prints, each with four toes and visible claw marks.
    for step in range(4):
        x = (step % 2) * 0.34 - 0.17
        z = 0.75 - step * 0.45
        b.box(MUD, (x, 0.012, z), (0.19, 0.02, 0.16), yaw=0.2)
        for toe in range(4):
            tx = x + (toe - 1.5) * 0.075
            tz = z - 0.14 - (0.03 if toe in (1, 2) else 0.0)
            b.box(MUD, (tx, 0.013, tz), (0.055, 0.02, 0.07))
            b.box(MUD, (tx, 0.014, tz - 0.075), (0.016, 0.02, 0.06))
    b.box(CERAMIC, (0.62, 0.09, 0.0), (0.38, 0.16, 0.38))
    b.box(STONE, (0.62, 0.175, 0.0), (0.28, 0.02, 0.28))
    return b.batches()


def _cracked_jar() -> Batches:
    b = SceneryBuilder()
    for y, w in ((0.08, 0.34), (0.26, 0.52), (0.46, 0.56), (0.64, 0.42), (0.77, 0.26)):
        b.box(CLAY, (0.0, y, 0.0), (w, 0.19, w))
        b.box(CLAY, (0.0, y, 0.0), (w, 0.18, w), yaw=math.pi / 4)
    b.box(DARK_WOOD, (0.0, 0.89, 0.0), (0.30, 0.06, 0.30))
    for i in range(4):
        b.box(BLACK_DYE, (0.02 * (-1) ** i, 0.62 - i * 0.13, 0.40 - abs(i - 1) * 0.02), (0.03, 0.15, 0.03), roll=0.5 * (-1) ** i)
    for x, z in ((0.45, 0.25), (-0.42, 0.30), (0.36, -0.30)):
        b.box(CLAY, (x, 0.03, z), (0.16, 0.05, 0.11), yaw=x * 3)
    return b.batches()


def _pine_branch() -> Batches:
    b = SceneryBuilder()
    b.box(STONE, (-0.45, 0.12, 0.0), (0.42, 0.24, 0.42))
    b.box(FLAME, (-0.45, 0.42, 0.0), (0.18, 0.34, 0.18), yaw=0.6)
    b.box(DARK_WOOD, (-0.45, 0.64, 0.0), (0.34, 0.07, 0.34))
    b.box(BARK, (0.30, 0.80, 0.0), (0.12, 1.65, 0.12), roll=0.12)
    # Twisted fingers of the branch: the "claws" seen on the wall.
    for i, (y, length, roll) in enumerate(BRANCHES):
        x = 0.20 - math.cos(roll) * length * 0.5
        b.box(BARK, (x, y + math.sin(roll) * length * 0.5, i * 0.03), (length, 0.07, 0.07), roll=-roll)
        tip_x = 0.20 - math.cos(roll) * length
        b.box(PINE, (tip_x, y + math.sin(roll) * length, i * 0.03), (0.28, 0.14, 0.18), yaw=i, roll=0.4)
    return b.batches()


def _fallen_spear() -> Batches:
    b = SceneryBuilder()
    b.box(WOOD, (0.0, 0.07, 0.0), (1.85, 0.07, 0.07), yaw=0.45)
    tip = (math.cos(0.45) * 1.02, -math.sin(0.45) * 1.02)
    b.box(IRON, (tip[0], 0.07, tip[1]), (0.32, 0.05, 0.16), yaw=0.45)
    b.box(SPICE, (tip[0] * 0.78, 0.09, tip[1] * 0.78), (0.14, 0.12, 0.14), yaw=0.45)
    b.box(DARK_WOOD, (-0.35, 0.05, -0.45), (0.55, 0.08, 0.55), yaw=0.9)
    b.box(IRON, (-0.35, 0.11, -0.45), (0.18, 0.06, 0.18), yaw=0.9)
    return b.batches()


def build_clue_props() -> dict[tuple[str, bool], Batches]:
    """Keyed by (sector_id, is_real_clue)."""
    return {
        ("prejudice", True): _silk_on_nail(),
        ("prejudice", False): _foreigner_bag(),
        ("gossip", True): _paw_prints(),
        ("gossip", False): _cracked_jar(),
        ("condemnation", True): _pine_branch(),
        ("condemnation", False): _fallen_spear(),
    }
