"""Finding the angle from which a proof makes sense, and the player's inner voice."""

from pathlib import Path

import pytest
from modules.audio.public import NullAudioAdapter
from modules.rumor.public import GameOutcome, spoken_lines
from modules.world.public import Vec3
from session import HINT_AFTER_SEC, GameSession
from shared.clock import FakeClock
from shared.testing import open_sector, solve_angle

AUDIO_DIR = Path(__file__).resolve().parents[2] / "assets" / "audio"
SECTORS = ("prejudice", "gossip", "condemnation")


def _session() -> tuple[GameSession, FakeClock, NullAudioAdapter]:
    clock, audio = FakeClock(), NullAudioAdapter()
    return GameSession(clock=clock, skip_awakening=True, audio=audio), clock, audio


def _layout(session: GameSession, sector: str):
    return next(l for l in session.snapshots()[1].layouts if l.sector_id == sector)


def _go(session: GameSession, spot: Vec3, dx: float = 0.0) -> None:
    session._world.teleport_player(Vec3(spot.x + dx, 1.7, spot.z))


def _examine(session: GameSession, sector: str) -> None:
    open_sector(session, sector)
    _go(session, _layout(session, sector).clue_pos)
    session.dismiss_clue_card()
    session.interact()


def _run(session: GameSession, clock: FakeClock, seconds: float, **keys: float) -> None:
    for _ in range(round(seconds / 0.1)):
        clock.advance(0.1)
        session.step(**keys)


def test_there_is_nothing_to_hunt_before_examining_the_proof() -> None:
    session, clock, _ = _session()
    session._world.look_from(_layout(session, "prejudice"))
    _run(session, clock, 2.0)

    assert session.angle_hunt() is None
    assert session.solved_scenes() == ()


def test_examining_a_proof_starts_the_hunt() -> None:
    session, _, audio = _session()

    _examine(session, "gossip")

    assert session.angle_hunt().sector_id == "gossip"
    assert session.angle_hunt().match < 1.0
    assert "thought_clue_gossip" in audio.cues_played
    assert "thought_angle_gossip" in audio.cues_played


def test_the_meter_rises_and_beeps_as_the_player_gets_closer() -> None:
    session, clock, audio = _session()
    _examine(session, "prejudice")
    layout = _layout(session, "prejudice")
    readings = []
    for off in (7.0, 4.0, 2.5, 1.4, 0.0):
        session._world.look_from(layout)
        _go(session, layout.view_pos, off)
        session.dismiss_clue_card()
        _run(session, clock, 0.1)
        readings.append(session.angle_hunt().match)

    assert readings == sorted(readings)
    assert readings[0] < 0.3
    assert readings[-1] == 1.0
    assert {"tune_1", "tune_2", "tune_3"} <= set(audio.cues_played)


def test_standing_on_the_spot_but_looking_away_does_not_lock() -> None:
    session, clock, _ = _session()
    _examine(session, "prejudice")
    session._world.look_from(_layout(session, "prejudice"))
    session._world.look(120.0, 0.0)

    _run(session, clock, 3.0)

    assert session.angle_hunt().match < 0.5
    assert session.solved_scenes() == ()


def test_passing_by_without_stopping_does_not_lock() -> None:
    session, clock, _ = _session()
    _examine(session, "prejudice")
    session._world.look_from(_layout(session, "prejudice"))
    _run(session, clock, 0.3)
    _go(session, _layout(session, "prejudice").view_pos, 3.0)
    _run(session, clock, 2.0)

    assert session.reveal() is None
    assert session.solved_scenes() == ()


@pytest.mark.parametrize("sector", SECTORS)
def test_holding_the_angle_shows_the_tiger_and_then_the_truth(sector: str) -> None:
    session, clock, audio = _session()
    _examine(session, sector)
    session.dismiss_clue_card()
    session._world.look_from(_layout(session, sector))

    _run(session, clock, 1.2)
    assert session.reveal() == (sector, 0.0)
    assert f"thought_see_{sector}" in audio.cues_played

    _run(session, clock, 5.0)
    assert session.reveal()[1] == 1.0
    assert f"thought_truth_{sector}" in audio.cues_played

    _run(session, clock, 2.0)
    assert session.reveal() is None
    assert session.solved_scenes() == (sector,)


def test_the_player_watches_the_reveal_without_moving() -> None:
    session, clock, _ = _session()
    _examine(session, "gossip")
    session.dismiss_clue_card()
    session._world.look_from(_layout(session, "gossip"))
    _run(session, clock, 1.2)
    before = session.snapshots()[1].player.pos

    _run(session, clock, 1.0, forward=1.0, dyaw=20.0)
    session.interact()

    assert session.snapshots()[1].player.pos == before
    assert session.reveal() is not None
    assert session.active_dialogue is None


def test_the_witness_waits_until_the_proof_is_understood() -> None:
    session, clock, _ = _session()
    _examine(session, "prejudice")
    witness = _layout(session, "prejudice").witness_pos
    session.dismiss_clue_card()
    _go(session, witness)
    session.interact()

    assert session.active_dialogue is None
    assert "ángulo" in session.status_banner
    assert session.snapshots()[0].belief_voices == 1

    solve_angle(session, clock, "prejudice")
    _go(session, witness)
    session.interact()

    assert session.active_dialogue is not None


def test_footprints_help_only_after_a_while() -> None:
    session, clock, _ = _session()
    _examine(session, "prejudice")
    assert not session.angle_hunt().hint

    _run(session, clock, HINT_AFTER_SEC + 0.5)

    assert session.angle_hunt().hint


def test_the_tiger_cuts_a_reveal_short() -> None:
    session, clock, _ = _session()
    _examine(session, "prejudice")
    session.dismiss_clue_card()
    session._world.look_from(_layout(session, "prejudice"))
    _run(session, clock, 1.2)
    for voices in ("a", "b"):
        session._rumor.make_mistake(voices)

    assert session.snapshots()[0].outcome == GameOutcome.CLIMAX_CHASE
    assert session.reveal() is None
    assert session.angle_hunt() is None


@pytest.mark.parametrize("sector", SECTORS)
def test_the_spot_is_reachable_and_away_from_the_proof(sector: str) -> None:
    session, _, _ = _session()
    layout = _layout(session, sector)

    assert not session._world._state._collides_with_walls(layout.view_pos.x, layout.view_pos.z)
    # Examining the proof does not already put the player on the angle.
    assert layout.view_pos.distance_xz(layout.clue_pos) > 3.5


@pytest.mark.parametrize("sector", SECTORS)
def test_the_player_can_walk_to_the_spot(sector: str) -> None:
    session, clock, _ = _session()
    _examine(session, sector)
    session.dismiss_clue_card()
    spot = _layout(session, sector).view_pos
    for _ in range(80):
        player = session.snapshots()[1].player
        if player.pos.distance_xz(spot) < 0.3:
            break
        import math

        heading = math.degrees(math.atan2(spot.x - player.pos.x, spot.z - player.pos.z))
        clock.advance(0.05)
        session.step(forward=1.0, dyaw=heading - player.yaw_deg)

    assert session.snapshots()[1].player.pos.distance_xz(spot) < 0.6


def test_every_thought_has_a_recording() -> None:
    lines = spoken_lines()

    assert len(lines) == 18
    for cue in lines:
        assert (AUDIO_DIR / f"{cue}.mp3").stat().st_size > 2000, cue
