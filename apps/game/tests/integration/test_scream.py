"""The tiger screams when it catches you, and the narrator speaks afterwards."""

import os

import pygame
import pytest
from modules.audio.public import NullAudioAdapter, PygameAudioAdapter
from modules.rendering.infrastructure.hud_panels import FLASH_TEXT, Fonts, draw_flash
from modules.rumor.public import GameOutcome, SectorId
from session import GameSession
from shared.clock import FakeClock

VOICE_CHANNEL = 2


def _chase() -> tuple[GameSession, NullAudioAdapter]:
    audio = NullAudioAdapter()
    session = GameSession(clock=FakeClock(), skip_awakening=True, audio=audio)
    session._rumor.confront_witness(SectorId.PREJUDICE, present_evidence=False)
    session._rumor.confront_witness(SectorId.GOSSIP, present_evidence=False)
    assert session.snapshots()[0].outcome == GameOutcome.CLIMAX_CHASE
    return session, audio


def test_being_caught_screams_and_then_tells_the_ending() -> None:
    session, audio = _chase()

    session._caught = True
    session._rumor.mark_caught_by_tiger()

    assert session.snapshots()[0].outcome == GameOutcome.DEFEAT_CAUGHT
    assert audio.cues_played[-2:] == ["screamer", "ending_defeat_caught"]
    assert session.flash()[0] == "screamer"


def test_escaping_with_nobody_calmed_does_not_scream() -> None:
    session, audio = _chase()

    session._escaped = True
    session._rumor.mark_escaped_gate()

    assert session.snapshots()[0].outcome == GameOutcome.DEFEAT_CAUGHT
    assert "screamer" not in audio.cues_played
    assert audio.cues_played[-1].startswith("ending_")


def test_the_narrator_waits_for_the_scream_to_end(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(os.environ, "SDL_AUDIODRIVER", "dummy")
    pygame.mixer.quit()
    audio = PygameAudioAdapter()
    try:
        audio.play_cue("screamer")
        channel = pygame.mixer.Channel(VOICE_CHANNEL)
        assert channel.get_busy()
        scream = channel.get_sound().get_length()

        audio.play_cue("ending_defeat_caught")

        assert channel.get_sound().get_length() == scream
        assert channel.get_queue() is not None
    finally:
        pygame.mixer.quit()


def test_the_scream_flash_says_what_happened() -> None:
    pygame.init()
    surface = pygame.Surface((640, 360), pygame.SRCALPHA)
    font = pygame.font.Font(None, 24)

    draw_flash(surface, Fonts(xs=font, sm=font, md=font, lg=font), "screamer", 0.8)

    assert FLASH_TEXT["screamer"] == "¡EL TIGRE TE ALCANZÓ!"
    assert surface.get_at((10, 10)).a > 0
