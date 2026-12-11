"""Story order, an unmistakable win, and neighbours that keep their distance."""

import math

import pytest
from modules.audio.public import NullAudioAdapter
from modules.rendering.infrastructure.hud_panels import FLASH_TEXT
from modules.rumor.public import GameOutcome
from modules.world.public import Vec3, WorldService
from session import GameSession
from shared.clock import FakeClock
from shared.testing import skip_angle_hunt


def _session() -> tuple[GameSession, FakeClock]:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True, audio=NullAudioAdapter())
    return session, clock


def _go(session: GameSession, spot: Vec3) -> None:
    session._world.teleport_player(Vec3(spot.x, 1.7, spot.z))


def _debunk(session: GameSession, clock: FakeClock, index: int) -> None:
    layout = session.snapshots()[1].layouts[index]
    for spot in (layout.clue_pos, layout.witness_pos):
        _go(session, spot)
        session.dismiss_clue_card()
        session.interact()
    for _ in range(2):
        clock.advance(1.1)
        answers = session.active_dialogue.answers
        session.choose_dialogue_option(next(n for n, a in enumerate(answers, 1) if a.correct))


@pytest.mark.parametrize("index", [1, 2])
@pytest.mark.parametrize("thing", ["clue_pos", "decoy_pos", "witness_pos"])
def test_a_later_scene_cannot_be_touched_before_its_turn(index: int, thing: str) -> None:
    session, _ = _session()
    skip_angle_hunt(session)
    _go(session, getattr(session.snapshots()[1].layouts[index], thing))

    session.interact()

    assert session.nearest_target() is None
    assert session.active_dialogue is None
    assert "Primero desmiente a la vendedora de sedas" in session.status_banner
    assert "Todavía no" in session.prompt_lines()[0]
    assert all(s.state.value == "pending" for s in session.snapshots()[0].sectors.values())


def test_a_later_witness_stays_quiet_until_their_turn() -> None:
    session, clock = _session()
    _go(session, session.snapshots()[1].layouts[2].witness_pos)

    clock.advance(0.1)
    session.step()

    assert session.heard_witnesses() == ()


def test_the_scenes_open_one_after_another_and_the_last_one_wins() -> None:
    session, clock = _session()
    skip_angle_hunt(session)

    _debunk(session, clock, 0)
    assert session.current_sector().value == "gossip"
    assert session.flash()[0] == "calm"
    _debunk(session, clock, 1)
    assert session.current_sector().value == "condemnation"
    _debunk(session, clock, 2)

    assert session.snapshots()[0].outcome == GameOutcome.VICTORY_FULL
    assert session.flash()[0] == "won"


def _walk(world: WorldService, seconds: float):
    for _ in range(int(seconds * 20)):
        world.step_crowd(0.05, 1)
        yield world.snapshot().townsfolk


def test_neighbours_never_stand_inside_things_or_each_other() -> None:
    world = WorldService()
    obstacles = world._state.obstacles()
    world.teleport_player(Vec3(0.0, 1.7, 200.0))

    for people in _walk(world, 180.0):
        for index, person in enumerate(people):
            for x, z, radius in obstacles:
                assert math.hypot(person.pos.x - x, person.pos.z - z) > radius - 0.25, (index, x, z)
            for other in people[index + 1 :]:
                assert person.pos.distance_xz(other.pos) > 0.55, (index, other.ident)


def test_walkers_keep_moving_instead_of_getting_stuck() -> None:
    world = WorldService()
    world.teleport_player(Vec3(0.0, 1.7, 200.0))
    stops: dict[int, set[int]] = {}

    for people in _walk(world, 180.0):
        for person in people:
            if not person.chats:
                stops.setdefault(person.ident, set()).add(person.next_stop)

    for ident, visited in stops.items():
        assert len(visited) > 1, f"walker {ident} never reached its next stop"


def test_running_out_of_time_after_calming_a_witness_never_says_you_won() -> None:
    session, clock = _session()
    skip_angle_hunt(session)
    for _ in range(150):
        clock.advance(1.0)
        session.step()
    _debunk(session, clock, 0)

    while not session.is_over:
        clock.advance(1.0)
        session.step()

    assert session.snapshots()[0].outcome == GameOutcome.DEFEAT_TIMEOUT
    flash = session.flash()
    assert flash is None or flash[0] != "won"


def test_a_bitter_win_does_not_claim_that_nobody_believes_any_more() -> None:
    session, clock = _session()
    skip_angle_hunt(session)
    layout = session.snapshots()[1].layouts[0]
    for spot in (layout.clue_pos, layout.witness_pos):
        _go(session, spot)
        session.dismiss_clue_card()
        session.interact()
    for _ in range(2):  # one warning, then one more believer
        clock.advance(1.1)
        answers = session.active_dialogue.answers
        session.choose_dialogue_option(next(n for n, a in enumerate(answers, 1) if not a.correct))
    for _ in range(2):
        clock.advance(1.1)
        answers = session.active_dialogue.answers
        session.choose_dialogue_option(next(n for n, a in enumerate(answers, 1) if a.correct))
    _debunk(session, clock, 1)
    _debunk(session, clock, 2)

    assert session.snapshots()[0].outcome == GameOutcome.VICTORY_BITTER
    assert session.flash()[0] == "won"
    assert "nadie" not in FLASH_TEXT["won"]
