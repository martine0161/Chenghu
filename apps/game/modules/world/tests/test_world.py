"""Unit tests for Story Mode 3D world, Fear Vision, and tiger pursuit."""

import itertools

import pytest
from modules.world.public import TargetKind, Vec3, WorldService


def test_player_clamped_within_guided_street_bounds() -> None:
    world = WorldService()
    world.move(forward=-1.0, strafe=0.0, dt=20.0)
    snap = world.snapshot()
    assert abs(snap.player.pos.x) <= snap.half_x
    assert snap.min_z <= snap.player.pos.z <= snap.max_z


def test_awakening_raises_eye_height_and_fear_vision_toggles() -> None:
    world = WorldService()
    assert world.snapshot().player.pos.y < 1.0
    world.step_awakening(3.0)
    assert world.snapshot().player.pos.y >= 1.65
    assert world.toggle_fear_vision() is True
    assert world.toggle_fear_vision() is False


def test_nearest_interactable_detects_prejudice_witness() -> None:
    world = WorldService()
    world.stand_up()
    witness = world.snapshot().layouts[0].witness_pos
    world.teleport_player(Vec3(witness.x, 1.7, witness.z + 1.0))
    target = world.nearest_interactable({"prejudice": "pending"})
    assert target is not None
    assert target.sector_id == "prejudice"
    assert target.kind == TargetKind.WITNESS


def test_tiger_stages_and_chases_stationary_player() -> None:
    world = WorldService()
    world.stand_up()
    world.set_tiger_stage(3)
    caught = False
    for _ in range(150):
        c, escaped = world.step_climax(dt=0.1)
        assert not escaped
        if c:
            caught = True
            break
    assert caught


def test_all_story_waypoints_and_interactables_are_unobstructed() -> None:
    world = WorldService()
    snap = world.snapshot()
    state = world._state

    points = [snap.friend_pos]
    for layout in snap.layouts:
        points.extend([layout.clue_pos, layout.decoy_pos, layout.witness_pos])

    for pt in points:
        assert abs(pt.x) <= snap.half_x
        assert snap.min_z <= pt.z <= snap.max_z
        assert not state._collides_with_walls(pt.x, pt.z)

    # Interpolated walk along the main street centerline from entrance to Scene 3 and back to gate
    waypoints = [
        (0.0, 21.0),
        (0.0, 5.0),
        (0.0, -8.0),
        (0.0, -21.0),
        (0.0, 23.0),
    ]
    for (x1, z1), (x2, z2) in itertools.pairwise(waypoints):
        for step in range(21):
            t = step / 20.0
            x = x1 + (x2 - x1) * t
            z = z1 + (z2 - z1) * t
            assert not state._collides_with_walls(x, z)


def test_strafe_right_moves_positive_x_when_facing_negative_z() -> None:
    world = WorldService()
    world.stand_up()
    start_x = world.snapshot().player.pos.x
    world.move(forward=0.0, strafe=1.0, dt=0.5)
    assert world.snapshot().player.pos.x > start_x + 1.0

    world.move(forward=0.0, strafe=-1.0, dt=0.5, sprint=True)
    assert world.snapshot().player.pos.x < start_x


def test_tiger_roars_before_charging_so_the_player_can_react() -> None:
    world = WorldService()
    witness = world.snapshot().layouts[2].witness_pos
    world.teleport_player(Vec3(witness.x, 1.7, witness.z + 1.0))
    world.set_tiger_stage(3)

    for _ in range(14):  # 1.4 s standing still
        caught, _ = world.step_climax(dt=0.1)
        assert not caught


@pytest.mark.parametrize("x", [-3.0, 0.0, 3.0])
def test_running_north_anywhere_in_front_of_the_gate_escapes(x: float) -> None:
    world = WorldService()
    world.set_tiger_stage(3)
    world.teleport_player(Vec3(x, 1.7, world.snapshot().max_z))
    world.snapshot().tiger.chase_elapsed_sec = 10.0  # the gate has opened

    assert world.step_climax(dt=0.1) == (False, True)
