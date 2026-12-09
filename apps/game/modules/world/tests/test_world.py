"""Unit tests for Story Mode 3D world, Fear Vision, and tiger pursuit."""

from modules.world.public import TargetKind, WorldService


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
    world.move(forward=1.0, strafe=0.0, dt=3.3)  # z = 21 - 15.84 = 5.16 (near witness at z=5)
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
