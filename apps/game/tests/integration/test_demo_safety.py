"""Guards against the ways a live demo can go wrong."""

import os

import pygame
import pytest
from controls import KeyAction, answer_for_key, route_key, should_pause_on_focus_loss
from modules.audio.public import NullAudioAdapter, PygameAudioAdapter
from modules.rendering.infrastructure.hud_panels import FLASH_TEXT
from modules.world.public import Vec3
from session import GameSession
from shared.clock import FakeClock
from shared.testing import skip_angle_hunt


def _open_dialogue(session: GameSession, index: int = 0) -> None:
    witness = session.snapshots()[1].layouts[index].witness_pos
    session._world.teleport_player(Vec3(witness.x, 1.7, witness.z + 1.0))
    session.interact()


def _examine_clue(session: GameSession, index: int = 0) -> None:
    clue = session.snapshots()[1].layouts[index].clue_pos
    session._world.teleport_player(Vec3(clue.x, 1.7, clue.z))
    session.interact()
    skip_angle_hunt(session)


def test_talking_without_the_clue_never_punishes() -> None:
    session = GameSession(clock=FakeClock(), skip_awakening=True)

    _open_dialogue(session)

    assert session.active_dialogue is None
    assert session.snapshots()[0].belief_voices == 1
    assert "busca una prueba" in session.status_banner


def test_silence_counts_as_a_mistake() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)
    _examine_clue(session)
    _open_dialogue(session)

    clock.advance(30.1)
    session.step()
    assert session.snapshots()[0].belief_voices == 1  # only a warning
    clock.advance(30.1)
    session.step()

    assert session.snapshots()[0].belief_voices == 2
    assert session.active_dialogue is not None
    assert session.active_dialogue.reaction


def test_a_mistake_removes_that_answer_without_any_warning_text() -> None:
    session = GameSession(clock=FakeClock(), skip_awakening=True)
    _examine_clue(session)
    _open_dialogue(session)
    banner = session.status_banner

    session.choose_dialogue_option(2)

    assert session.active_dialogue is not None
    assert len(session.active_dialogue.answers) == 2
    assert session.status_banner == banner


@pytest.mark.parametrize(
    ("key", "playing", "paused", "expected"),
    [
        (pygame.K_r, True, False, None),
        (pygame.K_r, True, True, KeyAction.RESTART),
        (pygame.K_r, False, False, KeyAction.RESTART),
        (pygame.K_ESCAPE, True, False, KeyAction.PAUSE),
        (pygame.K_ESCAPE, True, True, KeyAction.RESUME),
        (pygame.K_ESCAPE, False, False, None),
        (pygame.K_q, True, False, None),
        (pygame.K_q, True, True, KeyAction.QUIT),
        (pygame.K_q, False, False, KeyAction.QUIT),
        (pygame.K_w, True, False, None),
    ],
)
def test_system_keys_cannot_end_a_match_by_accident(
    key: int, playing: bool, paused: bool, expected: KeyAction | None
) -> None:
    assert route_key(key, started=True, playing=playing, paused=paused) == expected


def test_r_does_nothing_on_the_title_screen() -> None:
    assert route_key(pygame.K_r, started=False, playing=False, paused=False) is None


def test_a_new_voice_line_replaces_the_previous_one(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(os.environ, "SDL_AUDIODRIVER", "dummy")
    pygame.mixer.quit()
    audio = PygameAudioAdapter()
    try:
        assert not audio.is_voice_playing()
        audio.play_cue("witness_gossip")
        first = pygame.mixer.Channel(2).get_sound()
        audio.play_cue("reply_condemnation_1_0")

        assert audio.is_voice_playing()
        assert pygame.mixer.Channel(2).get_sound() is not first
        busy = [pygame.mixer.Channel(i).get_busy() for i in range(3, pygame.mixer.get_num_channels())]
        assert not any(busy)
    finally:
        pygame.mixer.quit()


class _TalkingAudio(NullAudioAdapter):
    def is_voice_playing(self) -> bool:
        return True


def test_witness_callouts_wait_for_the_current_voice_line() -> None:
    audio = _TalkingAudio()
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True, audio=audio)
    witness = session.snapshots()[1].layouts[0].witness_pos
    session._world.teleport_player(Vec3(witness.x, 1.7, witness.z + 3.0))

    clock.advance(0.1)
    session.step()

    assert not any(cue.startswith("witness_") for cue in audio.cues_played)


def test_pressing_an_answer_twice_costs_only_one_mistake() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)
    _examine_clue(session)
    _open_dialogue(session)

    session.choose_dialogue_option(2)
    clock.advance(0.2)
    session.choose_dialogue_option(2)

    assert session.snapshots()[0].belief_voices == 1
    assert session.active_dialogue is not None
    assert len(session.active_dialogue.answers) == 2

    clock.advance(1.0)
    session.choose_dialogue_option(2)

    assert session.snapshots()[0].belief_voices == 2


def test_a_double_press_does_not_answer_the_next_question() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)
    _examine_clue(session)
    _open_dialogue(session)

    session.choose_dialogue_option(1)
    session.choose_dialogue_option(2)

    assert session.active_dialogue is not None
    assert session.active_dialogue.step == 1
    assert session.snapshots()[0].belief_voices == 1


def test_a_witness_callout_never_erases_the_clue_just_found() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)
    _examine_clue(session)
    found = session.status_banner

    clock.advance(0.1)
    session.step()

    assert session.status_banner == found


def test_the_interrogation_keeps_the_clue_in_sight() -> None:
    session = GameSession(clock=FakeClock(), skip_awakening=True)
    _examine_clue(session)
    _open_dialogue(session)

    assert session.active_dialogue is not None
    assert "tela" in session.active_dialogue.clue.lower()


@pytest.mark.parametrize(
    ("playing", "paused", "expected"),
    [(True, False, True), (True, True, False), (False, False, False)],
)
def test_losing_the_window_pauses_a_match(playing: bool, paused: bool, expected: bool) -> None:
    assert should_pause_on_focus_loss(pygame.WINDOWFOCUSLOST, playing=playing, paused=paused) == expected
    assert not should_pause_on_focus_loss(pygame.KEYDOWN, playing=playing, paused=paused)


@pytest.mark.parametrize(
    ("key", "option"),
    [(pygame.K_1, 1), (pygame.K_2, 2), (pygame.K_3, 3), (pygame.K_KP1, 1), (pygame.K_KP3, 3), (pygame.K_w, None)],
)
def test_answers_work_from_both_number_rows(key: int, option: int | None) -> None:
    assert answer_for_key(key) == option


def test_other_witnesses_still_call_out_while_a_clue_is_pending() -> None:
    audio = NullAudioAdapter()
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True, audio=audio)
    _examine_clue(session)
    found = session.status_banner

    witness = session.snapshots()[1].layouts[1].witness_pos
    session._world.teleport_player(Vec3(witness.x, 1.7, witness.z + 3.0))
    # The first witness may be in range too, so give every callout a frame.
    for _ in range(3):
        clock.advance(0.1)
        session.step()

    assert "witness_gossip" in audio.cues_played
    assert session.status_banner == found


def test_every_new_believer_is_announced() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)

    clock.advance(180.1)
    session.step()

    flash = session.flash()
    assert flash is not None
    assert flash[0] == "error"
    assert "DOS personas" in FLASH_TEXT["error"]
    assert "TRES personas" in FLASH_TEXT["tiger"]
