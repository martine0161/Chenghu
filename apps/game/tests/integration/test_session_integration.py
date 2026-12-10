"""Integration tests for Story Mode GameSession and AudioPort."""

import random

from modules.audio.public import NullAudioAdapter
from modules.rumor.public import GameOutcome
from modules.world.public import Vec3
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
    tensions = []
    for _ in range(260):
        clock.advance(1.0)
        session.step()
        tensions.append(audio.tension)
    rumor_snap, _ = session.snapshots()
    assert rumor_snap.outcome == GameOutcome.DEFEAT_CAUGHT
    assert max(tensions) == 3
    assert audio.tension == 1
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
    assert len(prompts) == 5  # without the clue the player is offered a way out
    assert prompts[4] == "[E] Volver a investigar"
    assert "seda naranja" in prompts[2].lower()
    assert "especias" in prompts[3].lower()


def _open_first_dialogue(session: GameSession) -> None:
    witness = session.snapshots()[1].layouts[0].witness_pos
    clue = session.snapshots()[1].layouts[0].clue_pos
    session._world.teleport_player(Vec3(clue.x, 1.7, clue.z))
    session.interact()
    session._world.teleport_player(Vec3(witness.x, 1.7, witness.z + 1.0))
    session.interact()


def test_correct_answer_position_is_shuffled_and_still_resolves_the_scene() -> None:
    positions = set()
    for seed in range(12):
        session = GameSession(clock=FakeClock(), skip_awakening=True, rng=random.Random(seed))
        _open_first_dialogue(session)
        dialogue = session.active_dialogue
        assert dialogue is not None
        truth = "Era tu propia seda naranja enganchada en el clavo"
        lines = session.prompt_lines()
        position = 1 if lines[2].endswith(truth) else 2
        assert lines[position + 1] == f"[{position}] {truth}"
        positions.add(position)

        session.choose_dialogue_option(position)
        assert session.snapshots()[0].debunked_count == 1

    assert positions == {1, 2}
