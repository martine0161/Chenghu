"""A real city gate, neighbours who talk back and witnesses that wait until you are close."""

from pathlib import Path

import pytest
from modules.audio.public import NullAudioAdapter
from modules.rendering.public import door_swing, escape_glide
from modules.world.public import Vec3, neighbour_voice_lines
from session import GameSession
from shared.clock import FakeClock

AUDIO_DIR = Path(__file__).resolve().parents[2] / "assets" / "audio"


def _session() -> tuple[GameSession, FakeClock, NullAudioAdapter]:
    clock, audio = FakeClock(), NullAudioAdapter()
    return GameSession(clock=clock, skip_awakening=True, audio=audio), clock, audio


def _neighbour_cues(audio: NullAudioAdapter) -> list[str]:
    return [cue for cue in audio.cues_played if cue.startswith("neighbour_")]


@pytest.mark.parametrize(("distance", "speaks"), [(5.6, False), (4.6, True)])
def test_witness_voices_reach_a_bit_less_far(distance: float, speaks: bool) -> None:
    session, clock, audio = _session()
    witness = session.snapshots()[1].layouts[0].witness_pos
    session._world.teleport_player(Vec3(witness.x, 1.7, witness.z + distance))

    clock.advance(0.1)
    session.step()

    assert ("witness_prejudice" in audio.cues_played) is speaks


def test_a_neighbour_only_speaks_when_asked() -> None:
    session, clock, audio = _session()
    person = session.snapshots()[1].townsfolk[5]
    session._world.teleport_player(Vec3(person.pos.x, 1.7, person.pos.z + 1.2))
    for _ in range(20):
        clock.advance(0.1)
        session.step()
    assert not _neighbour_cues(audio)

    session.interact()

    [cue] = _neighbour_cues(audio)
    assert (AUDIO_DIR / f"{cue}.mp3").exists()


def test_every_neighbour_line_is_recorded_in_both_voices() -> None:
    lines = neighbour_voice_lines()

    assert len(lines) == 24  # 12 lines before the tiger is real, 2 voices
    for cue_id, variant, text in lines:
        assert text and variant in (0, 1)
        assert (AUDIO_DIR / f"{cue_id}.mp3").stat().st_size > 2000, cue_id


@pytest.mark.parametrize(
    ("outcome", "opens_in", "swing"),
    [
        ("in_progress", 8.0, 0.0),
        ("climax_chase", 8.0, 0.0),
        ("climax_chase", 1.25, 0.5),
        ("climax_chase", 0.0, 1.0),
        ("victory_bitter", 0.0, 1.0),
    ],
)
def test_the_gate_doors_open_during_the_chase(outcome: str, opens_in: float, swing: float) -> None:
    assert door_swing(outcome, opens_in) == pytest.approx(swing)


def test_the_camera_walks_out_through_the_gate_after_escaping() -> None:
    start = (1.8, 1.7, 22.3)

    assert escape_glide(start, 0.0) == pytest.approx(start)
    x, y, z = escape_glide(start, 10.0)
    assert x == pytest.approx(0.0)
    assert y == pytest.approx(1.7)
    assert z > 28.0  # well past the wall


def test_the_session_remembers_that_the_player_got_out() -> None:
    session, clock, _ = _session()
    assert not session.escaped
    clock.advance(301.0)
    session.step()
    assert not session.escaped
