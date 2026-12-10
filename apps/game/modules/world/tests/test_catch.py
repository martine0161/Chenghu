import math

from modules.world.public import Vec3, WorldService


def test_a_caught_player_sees_the_tiger_in_front_of_them() -> None:
    world = WorldService()
    world.teleport_player(Vec3(0.0, 1.7, 0.0))
    world.set_tiger_stage(3)
    caught = False
    for _ in range(900):
        caught, _escaped = world.step_climax(1 / 60)
        if caught:
            break
    assert caught

    snap = world.snapshot()
    yaw = math.radians(snap.player.yaw_deg)
    dx = snap.tiger.pos.x - snap.player.pos.x
    dz = snap.tiger.pos.z - snap.player.pos.z
    assert 2.5 < math.hypot(dx, dz) < 3.5
    assert dx * math.sin(yaw) + dz * math.cos(yaw) > 0  # ahead, not behind
