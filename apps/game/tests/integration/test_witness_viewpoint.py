"""Standing where the witness stood: the illusion, and the player's inner voice."""

from pathlib import Path

import pytest
from modules.audio.public import NullAudioAdapter
from modules.rumor.public import SectorId, spoken_lines
from modules.world.public import Vec3
from session import GameSession
from shared.clock import FakeClock

AUDIO_DIR = Path(__file__).resolve().parents[2] / "assets" / "audio"
SECTORS = ("prejudice", "gossip", "condemnation")


def _session() -> tuple[GameSession, FakeClock, NullAudioAdapter]:
    clock, audio = FakeClock(), NullAudioAdapter()
    return GameSession(clock=clock, skip_awakening=True, audio=audio), clock, audio


def _layout(session: GameSession, sector: str):
    return next(l for l in session.snapshots()[1].layouts if l.sector_id == sector)


def _go(session: GameSession, spot: Vec3, dx: float = 0.0) -> None:
    session._world.teleport_player(Vec3(spot.x + dx, 1.7, spot.z))


def _hear(session: GameSession, sector: str) -> None:
    _go(session, _layout(session, sector).witness_pos)
    session.interact()


@pytest.mark.parametrize("sector", SECTORS)
def test_standing_on_the_footprints_shows_what_the_witness_saw(sector: str) -> None:
    session, _, audio = _session()
    _hear(session, sector)
    _go(session, _layout(session, sector).view_pos, 1.0)
    assert session.prompt_lines()[0] == "Pulsa [E] para mirar desde donde miró el testigo"

    session.interact()

    player = session.snapshots()[1].player
    assert player.pos.distance_xz(_layout(session, sector).view_pos) < 0.01
    assert (player.yaw_deg, player.pitch_deg) == (180.0, 7.0)
    assert f"thought_see_{sector}" in audio.cues_played
    assert session.viewed_scenes() == ()


def test_stepping_aside_breaks_the_picture_and_moves_on_to_the_proof() -> None:
    session, clock, audio = _session()
    _hear(session, "prejudice")
    _go(session, _layout(session, "prejudice").view_pos)
    session.interact()

    for _ in range(12):
        clock.advance(0.05)
        session.step(strafe=1.0)

    assert session.viewed_scenes() == ("prejudice",)
    assert "thought_broke_prejudice" in audio.cues_played
    assert "busca la prueba" in session.status_banner


def test_there_is_nothing_to_look_at_before_hearing_the_story() -> None:
    session, _, _ = _session()
    _go(session, _layout(session, "gossip").view_pos)

    assert session.viewpoint_here() is None


def test_a_seen_illusion_can_be_seen_again_without_nagging() -> None:
    session, _, _ = _session()
    _hear(session, "prejudice")
    spot = _layout(session, "prejudice").view_pos
    session._viewed.add(SectorId.PREJUDICE)

    _go(session, spot, 1.5)
    assert session.viewpoint_here() is None
    _go(session, spot, 0.5)
    assert session.viewpoint_here() == SectorId.PREJUDICE


@pytest.mark.parametrize("sector", SECTORS)
def test_the_footprints_are_clear_of_walls_and_of_other_actions(sector: str) -> None:
    session, _, _ = _session()
    layout = _layout(session, sector)

    assert not session._world._state._collides_with_walls(layout.view_pos.x, layout.view_pos.z)
    for other in (layout.witness_pos, layout.clue_pos, layout.decoy_pos):
        assert layout.view_pos.distance_xz(other) > 3.0


def test_examining_things_is_read_aloud() -> None:
    session, _, audio = _session()
    layout = _layout(session, "prejudice")

    _go(session, layout.decoy_pos)
    session.interact()
    _go(session, layout.clue_pos)
    session.interact()

    assert "thought_decoy_prejudice" in audio.cues_played
    assert "thought_clue_prejudice" in audio.cues_played


def test_every_thought_has_a_recording() -> None:
    lines = spoken_lines()

    assert len(lines) == 14
    for cue in lines:
        assert (AUDIO_DIR / f"{cue}.mp3").stat().st_size > 2000, cue
