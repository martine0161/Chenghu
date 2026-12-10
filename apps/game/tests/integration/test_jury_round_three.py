"""Behaviour asked for by the third jury round."""

from session import GameSession
from shared.clock import FakeClock


def _session() -> tuple[GameSession, FakeClock]:
    clock = FakeClock()
    return GameSession(clock=clock, skip_awakening=True), clock


def test_the_shadow_tiger_waits_beside_the_street_not_on_it() -> None:
    session, _ = _session()

    session._rumor.make_mistake("a")
    world = session.snapshots()[1]

    assert world.tiger.stage == 2
    assert abs(world.tiger.pos.x) >= 5.5
    for layout in world.layouts:
        for spot in (layout.witness_pos, layout.clue_pos):
            assert world.tiger.pos.distance_xz(spot) > 3.0
