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


def test_session_awakening_requires_looking_at_friend() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, started=False)
    session.start()

    # Turn 180 degrees away from friend
    clock.advance(0.5)
    session.step(dyaw=180.0)
    session.interact()
    assert session.snapshots()[0].outcome == GameOutcome.AWAKENING

    # Turn back to face friend and interact
    clock.advance(0.5)
    session.step(dyaw=180.0)
    session.interact()
    assert session.snapshots()[0].outcome == GameOutcome.IN_PROGRESS


def test_session_proximity_callout_and_real_deduction_prompts() -> None:
    clock = FakeClock()
    audio = NullAudioAdapter()
    session = GameSession(clock=clock, skip_awakening=True, audio=audio)
    assert "guide_start" in audio.cues_played

    # Walk forward toward Scene 1 witness (z=21 -> z=13, within 10.5m of z=5)
    for _ in range(18):
        clock.advance(0.1)
        session.step(forward=1.0)
    assert "witness_prejudice" in audio.cues_played

    # Reach witness and verify real deduction options (not generic placeholder)
    for _ in range(18):
        clock.advance(0.1)
        session.step(forward=1.0)
    session.interact()
    prompts = session.prompt_lines()
    assert len(prompts) == 4
    assert "seda naranja" in prompts[2].lower()
    assert "especias" in prompts[3].lower()
