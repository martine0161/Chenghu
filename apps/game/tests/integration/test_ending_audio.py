"""The heartbeat belongs to the chase, not to the ending screen."""

import os

import pygame
import pytest
from modules.audio.public import NullAudioAdapter, PygameAudioAdapter
from modules.rumor.public import GameOutcome
from modules.world.public import Vec3
from session import GameSession
from shared.clock import FakeClock
from shared.testing import skip_angle_hunt

HEARTBEAT_CHANNEL = 1


def _answer(
    session: GameSession, clock: FakeClock, index: int, *, with_a_mistake: bool = False
) -> None:
    layout = session.snapshots()[1].layouts[index]
    session._world.teleport_player(Vec3(layout.clue_pos.x, 1.7, layout.clue_pos.z))
    session.interact()
    skip_angle_hunt(session)
    session._world.teleport_player(Vec3(layout.witness_pos.x, 1.7, layout.witness_pos.z + 1.0))
    session.interact()
    for key in ([2, 2] if with_a_mistake else []) + [1, 1]:
        clock.advance(1.1)
        session.choose_dialogue_option(key)


def test_ending_with_two_voices_calms_the_tension() -> None:
    audio = NullAudioAdapter()
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True, audio=audio)
    _answer(session, clock, 0, with_a_mistake=True)
    assert audio.tension == 2

    _answer(session, clock, 1)
    _answer(session, clock, 2)

    assert session.snapshots()[0].outcome == GameOutcome.VICTORY_BITTER
    assert audio.tension == 1


def test_calm_tension_silences_the_heartbeat_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(os.environ, "SDL_AUDIODRIVER", "dummy")
    pygame.mixer.quit()
    audio = PygameAudioAdapter()
    try:
        audio.set_tension(3)
        assert pygame.mixer.Channel(HEARTBEAT_CHANNEL).get_busy()

        audio.set_tension(1)

        assert not pygame.mixer.Channel(HEARTBEAT_CHANNEL).get_busy()
    finally:
        pygame.mixer.quit()


def test_synthesized_sounds_play_at_their_own_speed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(os.environ, "SDL_AUDIODRIVER", "dummy")
    pygame.mixer.quit()
    pygame.mixer.init(frequency=44100)  # what pygame.init() leaves behind
    try:
        PygameAudioAdapter()

        assert pygame.mixer.get_init()[0] == 22050
    finally:
        pygame.mixer.quit()


@pytest.mark.parametrize(
    "later_cue", ["ending_victory_full", "thought_angle_prejudice", "thought_truth_prejudice"]
)
def test_the_ending_and_the_follow_up_thoughts_wait_for_the_last_line(
    monkeypatch: pytest.MonkeyPatch, later_cue: str
) -> None:
    monkeypatch.setitem(os.environ, "SDL_AUDIODRIVER", "dummy")
    pygame.mixer.quit()
    audio = PygameAudioAdapter()
    try:
        audio.play_cue("reply_condemnation_1_0")
        channel = pygame.mixer.Channel(2)
        line = channel.get_sound()

        audio.play_cue(later_cue)

        assert channel.get_sound() is not None
        assert channel.get_sound().get_length() == line.get_length()
        assert channel.get_queue() is not None
    finally:
        pygame.mixer.quit()
