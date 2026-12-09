"""Integration tests for Story Mode GameSession and AudioPort."""

from modules.audio.public import NullAudioAdapter
from modules.rumor.public import GameOutcome
from session import GameSession
from shared.clock import FakeClock


def test_session_awakening_transitions_to_in_progress_on_interact() -> None:
    clock = FakeClock()
    audio = NullAudioAdapter()
    session = GameSession(clock=clock, started=False, audio=audio)

    clock.advance(30.0)
    session.step()
    assert session.snapshots()[0].remaining_sec == 300.0

    session.start()
    assert "awakening_friend" in audio.cues_played
    assert session.snapshots()[0].outcome == GameOutcome.AWAKENING

    session.interact()
    assert session.snapshots()[0].outcome == GameOutcome.IN_PROGRESS


def test_session_stall_triggers_climax_and_capture() -> None:
    clock = FakeClock()
    audio = NullAudioAdapter()
    session = GameSession(clock=clock, skip_awakening=True, audio=audio)
    for _ in range(260):
        clock.advance(1.0)
        session.step()
    rumor_snap, _ = session.snapshots()
    assert rumor_snap.outcome == GameOutcome.DEFEAT_CAUGHT
    assert audio.tension == 3
    assert "tiger_roar" in audio.cues_played
