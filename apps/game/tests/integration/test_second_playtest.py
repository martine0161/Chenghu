"""Second playtest: losing at the first witness, a proof that would not close, silent endings."""

from pathlib import Path

import pytest
from modules.audio.public import NullAudioAdapter
from modules.rumor.public import ENDING_NARRATIONS, GameOutcome
from modules.world.public import Vec3
from session import GameSession
from shared.clock import FakeClock
from shared.testing import skip_angle_hunt

AUDIO_DIR = Path(__file__).resolve().parents[2] / "assets" / "audio"


def _new_session() -> tuple[GameSession, FakeClock, NullAudioAdapter]:
    clock, audio = FakeClock(), NullAudioAdapter()
    return GameSession(clock=clock, skip_awakening=True, audio=audio), clock, audio


def _go(session: GameSession, spot: Vec3) -> None:
    session._world.teleport_player(Vec3(spot.x, 1.7, spot.z))


def _open_interrogation(session: GameSession, index: int) -> None:
    layout = session.snapshots()[1].layouts[index]
    skip_angle_hunt(session)
    for spot in (layout.clue_pos, layout.witness_pos):
        _go(session, spot)
        session.dismiss_clue_card()
        session.interact()


def _press(session: GameSession, clock: FakeClock, *, correct: bool) -> None:
    clock.advance(1.1)
    answers = session.active_dialogue.answers
    session.choose_dialogue_option(
        next(i for i, a in enumerate(answers) if a.correct is correct) + 1
    )


def test_the_first_witness_can_never_release_the_tiger() -> None:
    session, clock, _ = _new_session()
    _open_interrogation(session, 0)

    for correct in (False, False, True, False, False, True):
        _press(session, clock, correct=correct)

    snap = session.snapshots()[0]
    assert snap.outcome == GameOutcome.IN_PROGRESS
    assert snap.belief_voices == 2
    assert snap.debunked_count == 1


def test_mistakes_with_a_second_witness_release_the_tiger() -> None:
    session, clock, _ = _new_session()
    _open_interrogation(session, 0)
    for correct in (False, False, True, True):
        _press(session, clock, correct=correct)

    _open_interrogation(session, 1)
    _press(session, clock, correct=False)

    assert session.snapshots()[0].outcome == GameOutcome.CLIMAX_CHASE


def test_a_wrong_answer_brings_a_hint_without_naming_the_right_one() -> None:
    session, clock, _ = _new_session()
    _open_interrogation(session, 0)
    assert not session.active_dialogue.hint

    _press(session, clock, correct=False)

    dialogue = session.active_dialogue
    right = next(a.text for a in dialogue.answers if a.correct)
    assert dialogue.hint.startswith("Pista:")
    assert right not in dialogue.hint


def test_pressing_e_again_closes_the_proof() -> None:
    session, _, audio = _new_session()
    _go(session, session.snapshots()[1].layouts[0].clue_pos)
    session.interact()
    assert session.clue_card() == "prejudice"
    played = len(audio.cues_played)

    session.interact()

    assert session.clue_card() is None
    assert len(audio.cues_played) == played


def _finish(session: GameSession, clock: FakeClock, story: str) -> None:
    if story in ("victory_full", "victory_bitter"):
        for index in range(3):
            _open_interrogation(session, index)
            if story == "victory_bitter" and index == 0:
                _press(session, clock, correct=False)
                _press(session, clock, correct=False)
            _press(session, clock, correct=True)
            _press(session, clock, correct=True)
        return
    if story == "defeat_timeout":
        clock.advance(301.0)
        session.step()
        return
    if story in ("victory_escape", "defeat_caught"):
        _open_interrogation(session, 0)
        for correct in (False, False, True, True):
            _press(session, clock, correct=correct)
        _open_interrogation(session, 1)
        _press(session, clock, correct=False)
    else:  # defeat_lie: nobody was ever convinced of the truth
        clock.advance(181.0)
        session.step()
        _open_interrogation(session, 0)
        _press(session, clock, correct=False)
        _press(session, clock, correct=False)
    world = session.snapshots()[1]
    if story == "defeat_caught":
        world.tiger.windup_sec = 99.0
        clock.advance(30.0)
    else:
        world.tiger.chase_elapsed_sec = 30.0
        _go(session, Vec3(world.gate_pos.x, 1.7, world.max_z))
        clock.advance(0.1)
    session.step()


@pytest.mark.parametrize("story", sorted(ENDING_NARRATIONS))
def test_each_ending_tells_its_own_story_aloud(story: str) -> None:
    session, clock, audio = _new_session()

    _finish(session, clock, story)

    assert [c for c in audio.cues_played if c.startswith("ending_")] == [f"ending_{story}"]
    assert session.ending_narration() == ENDING_NARRATIONS[story]
    assert (AUDIO_DIR / f"ending_{story}.mp3").stat().st_size > 20_000


def test_every_ending_explains_where_the_proverb_comes_from() -> None:
    assert len(ENDING_NARRATIONS) == 6
    assert len(set(ENDING_NARRATIONS.values())) == 6
    for text in ENDING_NARRATIONS.values():
        assert "rey de Wei" in text
