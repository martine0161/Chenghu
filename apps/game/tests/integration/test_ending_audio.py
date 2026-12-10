"""The heartbeat belongs to the chase, not to the ending screen."""

import os

import pygame
import pytest
from modules.audio.public import NullAudioAdapter, PygameAudioAdapter
from modules.rumor.public import GameOutcome
from modules.world.public import Vec3
from session import GameSession
from shared.clock import FakeClock

HEARTBEAT_CHANNEL = 1


def _answer(session: GameSession, index: int, *, correctly: bool) -> None:
    layout = session.snapshots()[1].layouts[index]
    if correctly:
        session._world.teleport_player(Vec3(layout.clue_pos.x, 1.7, layout.clue_pos.z))
        session.interact()
    session._world.teleport_player(Vec3(layout.witness_pos.x, 1.7, layout.witness_pos.z + 1.0))
    session.interact()
    session.choose_dialogue_option(1 if correctly else 2)


def test_ending_with_two_voices_calms_the_tension() -> None:
    audio = NullAudioAdapter()
    session = GameSession(clock=FakeClock(), skip_awakening=True, audio=audio)
    _answer(session, 0, correctly=False)
    assert audio.tension == 2

    _answer(session, 1, correctly=True)
    _answer(session, 2, correctly=True)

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
