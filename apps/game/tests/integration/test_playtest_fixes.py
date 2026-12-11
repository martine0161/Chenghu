"""Fixes from manual playtesting: too easy to lose, far-away voices, no fullscreen."""

from pathlib import Path

import pytest
from modules.audio.public import NullAudioAdapter
from modules.rendering.public import fit_viewport
from modules.rumor.public import GameOutcome
from modules.world.public import Vec3
from session import GameSession
from shared.clock import FakeClock
from shared.testing import skip_angle_hunt

AUDIO_DIR = Path(__file__).resolve().parents[2] / "assets" / "audio"


def _talk_to_first_witness() -> tuple[GameSession, FakeClock]:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)
    layout = session.snapshots()[1].layouts[0]
    skip_angle_hunt(session)
    for spot in (layout.clue_pos, layout.witness_pos):
        session._world.teleport_player(Vec3(spot.x, 1.7, spot.z))
        session.interact()
    return session, clock


def _answer_wrong(session: GameSession, clock: FakeClock) -> None:
    clock.advance(1.0)
    answers = session.active_dialogue.answers
    session.choose_dialogue_option(next(i for i, a in enumerate(answers) if not a.correct) + 1)


def test_the_first_mistake_is_only_a_warning() -> None:
    session, clock = _talk_to_first_witness()
    _answer_wrong(session, clock)

    snap = session.snapshots()[0]
    assert snap.belief_voices == 1
    assert snap.outcome == GameOutcome.IN_PROGRESS
    assert session.active_dialogue.reaction


def test_exploring_for_two_minutes_is_not_punished() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)
    clock.advance(150.0)
    session.step()
    assert session.snapshots()[0].belief_voices == 1


@pytest.mark.parametrize(("distance", "speaks"), [(9.0, False), (4.0, True)])
def test_a_witness_only_calls_out_when_the_player_is_close(distance: float, speaks: bool) -> None:
    clock, audio = FakeClock(), NullAudioAdapter()
    session = GameSession(clock=clock, skip_awakening=True, audio=audio)
    witness = session.snapshots()[1].layouts[0].witness_pos
    session._world.teleport_player(Vec3(witness.x, 1.7, witness.z + distance))

    clock.advance(0.1)
    session.step()

    assert ("witness_prejudice" in audio.cues_played) is speaks


def test_the_friend_has_a_voice() -> None:
    assert (AUDIO_DIR / "awakening_friend.mp3").stat().st_size > 2000


@pytest.mark.parametrize(
    ("screen", "expected"),
    [
        ((1280, 720), (0, 0, 1280, 720)),
        ((1920, 1080), (0, 0, 1920, 1080)),
        ((1920, 1200), (0, 60, 1920, 1080)),
        ((2560, 1080), (320, 0, 1920, 1080)),
    ],
)
def test_the_picture_fills_the_screen_without_stretching(screen, expected) -> None:
    assert fit_viewport((1280, 720), screen) == expected
