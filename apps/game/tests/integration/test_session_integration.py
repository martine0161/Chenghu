"""Integration tests for Story Mode GameSession and AudioPort."""

import random

from modules.audio.public import NullAudioAdapter
from modules.rumor.public import GameOutcome
from modules.world.public import Vec3
from session import GameSession
from shared.clock import FakeClock
from shared.testing import skip_angle_hunt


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


def test_session_standing_idle_convinces_one_person_and_runs_out_of_time() -> None:
    clock = FakeClock()
    audio = NullAudioAdapter()
    session = GameSession(clock=clock, skip_awakening=True, audio=audio)
    tensions = []
    for _ in range(301):
        clock.advance(1.0)
        session.step()
        tensions.append(audio.tension)
    rumor_snap, _ = session.snapshots()
    assert rumor_snap.outcome == GameOutcome.DEFEAT_TIMEOUT
    assert max(tensions) == 2
    assert audio.tension == 1
    assert "tiger_roar" not in audio.cues_played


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


def test_session_proximity_callout_and_interact_prompt_do_not_give_clues_away() -> None:
    clock = FakeClock()
    audio = NullAudioAdapter()
    session = GameSession(clock=clock, skip_awakening=True, audio=audio)
    assert "guide_start" in audio.cues_played

    # Step up to the first witness, still in the middle of the street.
    witness = session.snapshots()[1].layouts[0].witness_pos
    session._world.teleport_player(Vec3(0.0, 1.7, witness.z + 1.0))
    clock.advance(0.1)
    session.step()
    assert "witness_prejudice" in audio.cues_played

    layout = session.snapshots()[1].layouts[0]
    prompts = []
    for pos in (layout.clue_pos, layout.decoy_pos):
        session._world.teleport_player(Vec3(pos.x, 1.7, pos.z))
        prompts.append(session.prompt_lines()[0])
    # The real clue and the decoy are announced with the very same words.
    assert prompts[0] == prompts[1] == "Pulsa [E] para examinar el objeto"


def _open_first_dialogue(session: GameSession) -> None:
    witness = session.snapshots()[1].layouts[0].witness_pos
    clue = session.snapshots()[1].layouts[0].clue_pos
    session._world.teleport_player(Vec3(clue.x, 1.7, clue.z))
    session.interact()
    skip_angle_hunt(session)
    session._world.teleport_player(Vec3(witness.x, 1.7, witness.z + 1.0))
    session.interact()


def test_correct_answer_position_is_shuffled_and_still_resolves_the_scene() -> None:
    positions = set()
    for seed in range(30):
        clock = FakeClock()
        session = GameSession(clock=clock, skip_awakening=True, rng=random.Random(seed))
        _open_first_dialogue(session)
        for _question in range(2):
            dialogue = session.active_dialogue
            assert dialogue is not None
            position = next(i for i, a in enumerate(dialogue.answers, start=1) if a.correct)
            positions.add(position)
            clock.advance(1.1)
            session.choose_dialogue_option(position)

        assert session.snapshots()[0].debunked_count == 1
        assert session.snapshots()[0].belief_voices == 1

    assert positions == {1, 2, 3}
