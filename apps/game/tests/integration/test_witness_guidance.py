"""The player is always told, shown and led back to the witness."""

import math

import pytest
from modules.audio.public import NullAudioAdapter
from modules.rendering.infrastructure.moderngl_renderer import SECTOR_LABELS_ES, WITNESS_NAMES_ES
from modules.rendering.infrastructure.scenery import GARLAND_ROWS, PAIFANG_X, PAIFANG_ZS, POLE_X
from modules.rendering.infrastructure.signs import BOARD_WIDTH, place_signs
from modules.rumor.public import RETURNING, SectorId, spoken_lines
from modules.world.public import Vec3, WorldService
from session import REVEAL_SEC, GameSession
from shared.clock import FakeClock
from shared.testing import open_sector


def test_no_sign_is_pierced_by_a_post() -> None:
    layouts = WorldService().snapshot().layouts
    witnesses = [(lay.sector_id, (lay.witness_pos.x, lay.witness_pos.z)) for lay in layouts]
    posts = [(side * POLE_X, z) for side in (-1, 1) for z in GARLAND_ROWS]
    posts += [(side * PAIFANG_X, z) for side in (-1, 1) for z in PAIFANG_ZS]
    posts += [(lay.lantern_pos.x, lay.lantern_pos.z) for lay in layouts]

    for sign in place_signs(witnesses, SECTOR_LABELS_ES):
        for x, z in posts:
            crosses = abs(x - sign.x) < BOARD_WIDTH / 2 + 0.2 and abs(z - sign.z) < 0.4
            assert not crosses, (sign.text, x, z)


def _session() -> tuple[GameSession, FakeClock, NullAudioAdapter]:
    audio = NullAudioAdapter()
    clock = FakeClock()
    return GameSession(clock=clock, skip_awakening=True, audio=audio), clock, audio


def _wait(session: GameSession, clock: FakeClock, seconds: float) -> None:
    for _ in range(int(seconds * 4)):
        clock.advance(0.25)
        session.step()


def _solve(session: GameSession, clock: FakeClock, sector: str) -> None:
    """Examine the proof and stand on the spot until the reveal has played."""
    open_sector(session, sector)
    layout = next(lay for lay in session.snapshots()[1].layouts if lay.sector_id == sector)
    session._world.teleport_player(Vec3(layout.clue_pos.x, 1.7, layout.clue_pos.z))
    session.interact()
    session.dismiss_clue_card()
    session._world._state.look_from(layout)
    _wait(session, clock, REVEAL_SEC + 3.0)


@pytest.mark.parametrize("sector", [s.value for s in SectorId])
def test_the_inner_voice_says_who_to_go_back_to_once(sector: str) -> None:
    session, clock, audio = _session()

    _solve(session, clock, sector)
    _wait(session, clock, 20)

    cue = f"thought_return_{sector}"
    assert audio.cues_played.count(cue) == 1
    assert audio.cues_played.index(cue) > audio.cues_played.index(f"thought_truth_{sector}")
    assert spoken_lines()[cue] == RETURNING[SectorId(sector)]
    name = WITNESS_NAMES_ES[sector].split()[-1]
    assert name in RETURNING[SectorId(sector)]


def test_the_voice_waits_until_the_previous_line_ends() -> None:
    class Talking(NullAudioAdapter):
        busy = True

        def is_voice_playing(self) -> bool:
            return self.busy

    audio = Talking()
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True, audio=audio)
    _solve(session, clock, "prejudice")
    assert "thought_return_prejudice" not in audio.cues_played

    audio.busy = False
    _wait(session, clock, 1)

    assert "thought_return_prejudice" in audio.cues_played
    assert session.status_banner == RETURNING[SectorId.PREJUDICE]


def test_the_marker_is_over_the_witness_and_turns_ready_after_the_proof() -> None:
    session, clock, _ = _session()
    witness = session.snapshots()[1].layouts[0].witness_pos
    assert session.witness_marker() == (witness.x, witness.z, False)

    session._world.teleport_player(Vec3(witness.x, 1.7, witness.z + 2.0))
    session.interact()  # heard: now it is the proof's turn, and proofs are not marked
    assert session.witness_marker() is None

    _solve(session, clock, "prejudice")

    assert session.witness_marker() == (witness.x, witness.z, True)


def test_the_trail_back_to_the_witness_shows_at_once() -> None:
    session, clock, _ = _session()

    _solve(session, clock, "prejudice")

    witness = session.snapshots()[1].layouts[0].witness_pos
    x, z, strength = session.guide_trail()
    assert (x, z) == (witness.x, witness.z)
    assert strength == pytest.approx(1.0)


def test_the_trail_also_helps_someone_who_wanders_off_during_the_angle_hunt() -> None:
    session, clock, _ = _session()
    layouts = session.snapshots()[1].layouts
    session._world.teleport_player(Vec3(layouts[0].clue_pos.x, 1.7, layouts[0].clue_pos.z))
    session.interact()
    session.dismiss_clue_card()
    later = layouts[1].clue_pos
    session._world.teleport_player(Vec3(later.x - 2.0, 1.7, later.z))
    session._world._state.player.yaw_deg = math.degrees(math.atan2(1.0, 0.0))
    _wait(session, clock, 1)

    assert "flechas del suelo" in session.prompt_lines()[0]
    assert session.guide_trail()[:2] == (layouts[0].clue_pos.x, layouts[0].clue_pos.z)

    session._world.teleport_player(Vec3(0.0, 1.7, -2.0))  # following it back
    _wait(session, clock, 1)

    assert session.guide_trail() is not None
