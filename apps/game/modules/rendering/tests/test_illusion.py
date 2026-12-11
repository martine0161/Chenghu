"""The shards must complete each real object, and only from one angle."""

import math

import glm
import pytest
from modules.rendering.infrastructure.claw_shadow import WALL_Z, WRIST, fingertips
from modules.rendering.infrastructure.clue_props import (
    PROP_SCALE,
    PROP_TURN,
    prop_to_world,
)
from modules.rendering.infrastructure.illusion import (
    EYE_HEIGHT,
    build_illusion,
    projector,
    scatter,
    transition,
    viewing_basis,
)
from modules.rendering.infrastructure.illusion_art import (
    PICTURES,
    cloth_outline,
    paw_print_points,
)
from modules.world.public import WorldService

LAYOUTS = {layout.sector_id: layout for layout in WorldService().snapshot().layouts}


def _scene(sector: str):
    layout = LAYOUTS[sector]
    spot = (layout.view_pos.x, layout.view_pos.z)
    target = (layout.view_target.x, layout.view_target.y, layout.view_target.z)
    return spot, target, (layout.clue_pos.x, layout.clue_pos.z)


def _corners(shard):
    return [tuple(c + o for c, o in zip(shard.centre, corner, strict=True)) for corner in shard.corners]


def _drawn(sector: str):
    """The tiger as the player on the spot sees it: its shapes and how to project."""
    spot, target, clue = _scene(sector)
    project = projector(spot, target)
    return PICTURES[sector][0](clue, project), project, clue


def _gap(point, shapes) -> float:
    """Distance from a point of the picture to the nearest corner of any shape."""
    return min(math.dist(point, p) for shape in shapes for p in shape.points)


def test_the_cloth_is_the_chest_of_the_tiger() -> None:
    shapes, project, clue = _drawn("prejudice")

    for corner in cloth_outline(clue, project):
        assert _gap(corner, shapes) < 0.01, corner


def test_every_paw_stands_on_a_print() -> None:
    shapes, project, clue = _drawn("gossip")
    paws = [s for s in shapes if s.paint == "white" and s.layer == 2]

    prints = paw_print_points(clue, project)

    assert len(paws) == len(prints) == 4
    for (x, y), paw in zip(prints, paws, strict=True):
        assert min(p[1] for p in paw.points) == pytest.approx(y, abs=0.01)
        assert sum(p[0] for p in paw.points) / len(paw.points) == pytest.approx(x, abs=0.01)


def test_the_arm_of_the_tiger_starts_at_the_wrist_of_the_shadow() -> None:
    shapes, project, _ = _drawn("condemnation")
    arm = shapes[0]
    wrist = project((WRIST[0], WRIST[1], WALL_Z + 0.2))

    middle = tuple((arm.points[0][i] + arm.points[1][i]) / 2 for i in range(2))

    assert math.dist(middle, wrist) < 0.05


def test_the_whole_shadow_tiger_stays_in_front_of_the_wall() -> None:
    built = build_illusion("condemnation", *_scene("condemnation"))

    assert min(c[2] for s in built.tiger for c in _corners(s)) > WALL_Z + 0.15


def test_the_light_of_the_truth_ends_on_each_claw() -> None:
    spot, target, clue = _scene("condemnation")
    project = projector(spot, target)
    rays = PICTURES["condemnation"][1](clue, project)

    for x, y in fingertips(0.0):
        assert _gap(project((x, y, WALL_Z + 0.2)), rays) < 0.03


@pytest.mark.parametrize("sector", PICTURES)
def test_from_the_spot_the_shards_make_the_drawing(sector: str) -> None:
    spot, target, clue = _scene(sector)
    shapes, project, _ = _drawn(sector)

    seen = [project(c) for shard in build_illusion(sector, spot, target, clue).tiger for c in _corners(shard)]

    for shape in shapes:
        for point in shape.points:
            assert min(math.dist(point, other) for other in seen) < 1e-6


@pytest.mark.parametrize("sector", PICTURES)
def test_from_a_metre_and_a_half_aside_it_falls_apart(sector: str) -> None:
    spot, target, clue = _scene(sector)
    right = viewing_basis(spot, target)[0]
    aside = (spot[0] + right[0] * 1.5, spot[1] + right[2] * 1.5)
    from_spot, from_aside = projector(spot, target), projector(aside, target)

    moved = [
        math.dist(from_spot(s.centre), from_aside(s.centre))
        for s in build_illusion(sector, spot, target, clue).tiger
    ]

    # Not just shifted together: neighbours drift apart from each other.
    assert max(moved) - min(moved) > 0.3


@pytest.mark.parametrize("sector", PICTURES)
def test_no_shard_sinks_into_the_ground(sector: str) -> None:
    built = build_illusion(sector, *_scene(sector))

    assert all(c[1] >= 0.0 for s in (*built.tiger, *built.truth) for c in _corners(s))


@pytest.mark.parametrize("sector", PICTURES)
def test_higher_layers_float_nearer_so_details_stay_on_top(sector: str) -> None:
    spot, target, clue = _scene(sector)
    eye = (spot[0], EYE_HEIGHT, spot[1])
    shapes = _drawn(sector)[0]
    built = build_illusion(sector, spot, target, clue)
    eyes = [s for s in built.tiger if s.glow >= 1.0]

    assert any(shape.layer for shape in shapes)
    if eyes:
        body = [s for s in built.tiger if s not in eyes]
        assert min(math.dist(eye, s.centre) for s in eyes) < max(math.dist(eye, s.centre) for s in body)


def test_the_camera_the_game_uses_faces_the_picture() -> None:
    """The heading and tilt that lock the player match the geometry of the shards."""
    for sector, layout in LAYOUTS.items():
        yaw, pitch = math.radians(layout.view_yaw_deg), math.radians(layout.view_pitch_deg)
        camera = (math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch))
        spot, target, _ = _scene(sector)

        assert viewing_basis(spot, target)[2] == pytest.approx(camera, abs=1e-6)


@pytest.mark.parametrize("clue", [(-4.0, 3.0), (4.0, -10.0)])
def test_the_anchors_stand_where_the_renderer_draws_the_object(clue) -> None:
    model = glm.translate(glm.mat4(1.0), glm.vec3(clue[0], 0.0, clue[1]))
    model = glm.rotate(model, PROP_TURN if clue[0] < 0 else -PROP_TURN, glm.vec3(0, 1, 0))
    model = glm.scale(model, glm.vec3(PROP_SCALE))
    local = (0.3, 1.1, 0.2)

    drawn = model * glm.vec4(*local, 1.0)

    assert prop_to_world(local, clue) == pytest.approx((drawn.x, drawn.y, drawn.z), abs=1e-5)


def test_the_silk_scene_ends_with_nothing_but_the_cloth() -> None:
    built = build_illusion("prejudice", *_scene("prejudice"))

    assert transition(built, 1.0) == []
    assert len(transition(built, 0.0)) == len(built.tiger)


@pytest.mark.parametrize("sector", ["gossip", "condemnation"])
def test_the_tiger_turns_into_the_truth(sector: str) -> None:
    built = build_illusion(sector, *_scene(sector))

    assert {is_truth for is_truth, *_ in transition(built, 0.0)} == {False}
    assert {is_truth for is_truth, *_ in transition(built, 1.0)} == {True}
    for _, index, centre, size in transition(built, 1.0):
        assert centre == pytest.approx(built.truth[index].centre)
        assert size == 1.0


def test_shards_start_tumbling_only_after_leaving_the_spot() -> None:
    spot = (1.0, 5.0)

    assert scatter(spot, spot) == 0.0
    assert scatter((4.0, 5.0), spot) == 1.0
