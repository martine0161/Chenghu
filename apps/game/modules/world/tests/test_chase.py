"""The chase must be hard but winnable."""

import math

from modules.world.public import Vec3, WorldService

DT = 1 / 60


def _chase_from(z: float) -> WorldService:
    world = WorldService()
    world.teleport_player(Vec3(0.0, 1.7, z))
    world.look(-180.0, 0.0)  # face north, towards the gate
    world.set_tiger_stage(3)
    return world


def _run(
    world: WorldService, *, sprint: bool, reaction_sec: float | None, keep_forward: bool = False
) -> str:
    """Drive a player who runs for the gate and dodges `reaction_sec` after a warning."""
    warned_for = 0.0
    dodge_dir = 1.0
    for _ in range(int(14 / DT)):
        snap = world.snapshot()
        x = snap.player.pos.x
        # Facing north, a positive strafe moves towards negative x.
        towards_centre = 1.0 if x > 0 else -1.0
        strafe = towards_centre * 0.6 if abs(x) > 2.0 else 0.0
        forward = 1.0
        if snap.tiger.pounce_warning_sec > 0:
            if not warned_for:
                dodge_dir = towards_centre
            warned_for += DT
            if reaction_sec is not None and warned_for >= reaction_sec:
                strafe, forward = dodge_dir, 1.0 if keep_forward else 0.0
        else:
            warned_for = 0.0
        world.move(forward, strafe, DT, sprint=sprint)
        caught, escaped = world.step_climax(DT)
        if caught:
            return "caught"
        if escaped:
            return "escaped"
    return "timeout"


def test_walking_without_dodging_never_escapes() -> None:
    for z in (7.0, -6.0, -18.0):
        assert _run(_chase_from(z), sprint=False, reaction_sec=None) == "caught"


def test_sprinting_in_a_straight_line_is_not_enough_from_deep_in_the_market() -> None:
    for z in (-6.0, -18.0, -21.0, -24.0):
        assert _run(_chase_from(z), sprint=True, reaction_sec=None) == "caught"


def test_a_player_who_sprints_and_dodges_can_escape() -> None:
    for z in (7.0, -6.0, -18.0):
        assert _run(_chase_from(z), sprint=True, reaction_sec=0.25) == "escaped"


def test_dodging_works_without_letting_go_of_forward() -> None:
    for z in (7.0, -6.0, -18.0):
        for sprint in (True, False):
            world = _chase_from(z)
            world.set_tiger_stage(3)
            outcome = _run(world, sprint=sprint, reaction_sec=0.4, keep_forward=True)
            if sprint:
                assert outcome == "escaped", (z, sprint)


def test_sprinting_during_the_chase_drains_stamina() -> None:
    world = _chase_from(-18.0)
    for _ in range(int(3.2 / DT)):
        world.move(1.0, 0.0, DT, sprint=True)

    assert world.snapshot().player.exhausted
    assert not math.isclose(world.snapshot().player.stamina, 1.0)


def test_exploring_never_tires_the_player() -> None:
    world = WorldService()
    for _ in range(600):
        world.move(1.0, 0.0, DT, sprint=True)

    assert world.snapshot().player.stamina == 1.0
