"""Behaviour of the market townsfolk through the public world service."""

import math

import pytest
from modules.world.public import Vec3, WorldService

FAR_AWAY = Vec3(0.0, 1.7, 200.0)


def _positions(world: WorldService) -> list[tuple[float, float]]:
    return [(p.pos.x, p.pos.z) for p in world.snapshot().townsfolk]


def _run(world: WorldService, seconds: float, voices: int = 1) -> None:
    for _ in range(int(seconds * 20)):
        world.step_crowd(0.05, voices)


def test_market_is_populated_with_walkers_and_gossipers() -> None:
    world = WorldService()
    people = world.snapshot().townsfolk

    assert len(people) >= 10
    before = _positions(world)
    _run(world, 2.0)
    after = world.snapshot().townsfolk
    moved = [p for p, old in zip(after, before, strict=True) if math.dist((p.pos.x, p.pos.z), old) > 0.5]
    assert moved, "someone must be walking"
    assert any(p.walk == 0.0 and p.gesture > 0.0 for p in after), "someone must be chatting"


def test_townsfolk_stay_inside_the_street() -> None:
    world = WorldService()
    for _ in range(40):
        _run(world, 2.0)
        assert all(abs(x) <= 9.0 and -26.0 <= z <= 24.0 for x, z in _positions(world))


def test_nearby_townsperson_stops_and_faces_the_player() -> None:
    world = WorldService()
    person = world.snapshot().townsfolk[0]
    world.teleport_player(Vec3(person.pos.x, 1.7, person.pos.z + 1.2))

    _run(world, 0.5)

    person = world.snapshot().townsfolk[0]
    assert person.walk == 0.0
    assert math.cos(person.heading) > 0.9  # facing +Z, towards the player


def test_talking_needs_proximity_and_reflects_rumor_tension() -> None:
    world = WorldService()
    world.teleport_player(FAR_AWAY)
    assert world.talk_to_townsperson(1) is None

    person = world.snapshot().townsfolk[0]
    world.teleport_player(Vec3(person.pos.x, 1.7, person.pos.z + 1.2))
    calm = world.talk_to_townsperson(1)
    scared = world.talk_to_townsperson(2)

    assert calm and scared and calm != scared
    assert world.snapshot().townsfolk[0].speech == scared


def test_crowd_flees_once_the_tiger_is_real() -> None:
    world = WorldService()
    world.set_tiger_stage(3)
    tiger = world.snapshot().tiger.pos
    before = [math.dist((tiger.x, tiger.z), p) for p in _positions(world)]

    _run(world, 1.5, voices=3)

    after = [math.dist((tiger.x, tiger.z), p) for p in _positions(world)]
    assert sum(b > a for a, b in zip(before, after, strict=True)) >= len(before) * 0.8


def test_player_cannot_walk_through_a_character() -> None:
    world = WorldService()
    witness = world.snapshot().layouts[0].witness_pos
    world.teleport_player(Vec3(witness.x, 1.7, witness.z + 3.0))  # yaw 180 faces -Z

    for _ in range(100):
        world.move(1.0, 0.0, 0.05)

    assert world.snapshot().player.pos.distance_xz(witness) >= 0.7


@pytest.mark.parametrize("lane", [x / 10 for x in range(-44, -17, 2)])
@pytest.mark.parametrize(("start_z", "end_z", "yaw"), [(17.0, 10.0, 180.0), (-6.0, -15.0, 180.0), (-15.0, -7.0, 0.0)])
def test_walking_through_a_chatting_pair_never_traps_the_player(
    lane: float, start_z: float, end_z: float, yaw: float
) -> None:
    world = WorldService()
    world.teleport_player(Vec3(lane, 1.7, start_z))
    world.look(yaw - world.snapshot().player.yaw_deg, 0.0)

    for _ in range(240):  # 4 s at 60 fps, twice the time the walk needs
        world.step_crowd(1 / 60, 1)
        world.move(1.0, 0.0, 1 / 60)

    z = world.snapshot().player.pos.z
    assert z < end_z if yaw == 180.0 else z > end_z
