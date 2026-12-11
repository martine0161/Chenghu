"""Behaviour asked for by the third jury round."""

from modules.world.public import Vec3
from session import BANNER_SEC, CLUE_CARD_SEC, GameSession
from shared.clock import FakeClock
from shared.testing import skip_angle_hunt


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


def _examine_first_clue(session: GameSession) -> None:
    clue = session.snapshots()[1].layouts[0].clue_pos
    session._world.teleport_player(Vec3(clue.x, 1.7, clue.z + 0.8))
    session.interact()


def test_examining_a_proof_shows_its_picture_for_a_while() -> None:
    session, clock = _session()
    assert session.clue_card() is None

    _examine_first_clue(session)

    assert session.clue_card() == "prejudice"
    clock.advance(CLUE_CARD_SEC + 0.1)
    assert session.clue_card() is None


def test_the_picture_gets_out_of_the_way_of_the_questions() -> None:
    session, _ = _session()
    _examine_first_clue(session)
    skip_angle_hunt(session)

    witness = session.snapshots()[1].layouts[0].witness_pos
    session._world.teleport_player(Vec3(witness.x, 1.7, witness.z + 1.0))
    session.interact()

    assert session.active_dialogue is not None
    assert session.clue_card() is None


def test_walking_away_from_a_proof_closes_its_picture() -> None:
    session, _ = _session()
    _examine_first_clue(session)
    here = session.snapshots()[1].player.pos

    session._world.teleport_player(Vec3(here.x + 2.0, here.y, here.z))

    assert session.clue_card() is None


def test_old_messages_leave_the_screen() -> None:
    session, clock = _session()
    _examine_first_clue(session)
    assert any("Encontraste" in line for line in session.prompt_lines())

    clock.advance(BANNER_SEC + 0.1)

    assert not any("Encontraste" in line for line in session.prompt_lines())
