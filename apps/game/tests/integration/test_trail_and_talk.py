"""E acts on what the player looks at, and a floor trail helps whoever gets stuck."""

import math

import pytest
from modules.audio.public import NullAudioAdapter
from modules.rendering.infrastructure.trail import trail_chevrons
from modules.rumor.public import SectorId
from modules.world.public import Vec3
from session import TRAIL_AFTER_SEC, GameSession
from shared.clock import FakeClock
from shared.testing import skip_angle_hunt


def _session() -> tuple[GameSession, FakeClock, NullAudioAdapter]:
    audio = NullAudioAdapter()
    clock = FakeClock()
    return GameSession(clock=clock, skip_awakening=True, audio=audio), clock, audio


def _stand(session: GameSession, at: tuple[float, float], looking_at: Vec3) -> None:
    session._world.teleport_player(Vec3(at[0], 1.7, at[1]))
    session._world._state.player.yaw_deg = math.degrees(
        math.atan2(looking_at.x - at[0], looking_at.z - at[1])
    ) % 360.0


def _neighbour_beside_the_proof(session: GameSession) -> tuple[tuple[float, float], Vec3, Vec3]:
    clue = session.snapshots()[1].layouts[0].clue_pos
    me = (clue.x + 2.0, clue.z)
    neighbour = session.snapshots()[1].townsfolk[7]
    neighbour.pos = Vec3(me[0], 0.0, me[1] + 1.8)
    return me, clue, neighbour.pos


def test_looking_at_a_neighbour_beside_a_proof_talks_to_them() -> None:
    session, _, audio = _session()
    me, _, neighbour = _neighbour_beside_the_proof(session)
    _stand(session, me, neighbour)

    assert session.prompt_lines()[0] == "Pulsa [E] para escuchar al vecino"
    session.interact()

    assert audio.cues_played[-1].startswith("neighbour_")
    assert session.snapshots()[0].sectors[SectorId.PREJUDICE].state.value == "pending"


def test_looking_at_the_proof_still_examines_it_with_a_neighbour_around() -> None:
    session, _, _ = _session()
    me, clue, _ = _neighbour_beside_the_proof(session)
    _stand(session, me, clue)

    assert session.prompt_lines()[0] == "Pulsa [E] para examinar el objeto"
    session.interact()

    assert session.snapshots()[0].sectors[SectorId.PREJUDICE].state.value == "clue_found"


def test_a_neighbour_can_be_heard_beside_a_scene_whose_turn_has_not_come() -> None:
    session, _, audio = _session()
    later = session.snapshots()[1].layouts[1].clue_pos
    me = (later.x - 2.0, later.z)
    neighbour = session.snapshots()[1].townsfolk[7]
    neighbour.pos = Vec3(me[0], 0.0, me[1] + 1.8)
    _stand(session, me, neighbour.pos)

    session.interact()

    assert audio.cues_played[-1].startswith("neighbour_")


def _wait(session: GameSession, clock: FakeClock, seconds: float) -> None:
    for _ in range(int(seconds * 2)):
        clock.advance(0.5)
        session.step()


def test_the_trail_only_shows_after_a_while_without_progress() -> None:
    session, clock, _ = _session()
    _wait(session, clock, TRAIL_AFTER_SEC - 2)
    assert session.guide_trail() is None

    _wait(session, clock, 5)

    x, z, strength = session.guide_trail()
    witness = session.snapshots()[1].layouts[0].witness_pos
    assert (x, z) == (witness.x, witness.z)
    assert strength == pytest.approx(1.0)


def test_the_trail_goes_away_on_arrival_and_restarts_with_each_step() -> None:
    session, clock, _ = _session()
    _wait(session, clock, TRAIL_AFTER_SEC + 3)
    layout = session.snapshots()[1].layouts[0]

    _stand(session, (layout.witness_pos.x, layout.witness_pos.z + 2.0), layout.witness_pos)
    assert session.guide_trail() is None
    session.interact()  # hearing the witness is progress
    _wait(session, clock, 1)
    _stand(session, (0.0, 18.0), layout.clue_pos)

    assert session.guide_trail() is None
    _wait(session, clock, TRAIL_AFTER_SEC + 3)
    assert session.guide_trail()[:2] == (layout.clue_pos.x, layout.clue_pos.z)


def test_going_to_the_wrong_scene_shows_the_trail_at_once() -> None:
    session, clock, _ = _session()
    _wait(session, clock, 1)
    later = session.snapshots()[1].layouts[1].clue_pos
    _stand(session, (later.x - 2.0, later.z), later)

    assert "flechas del suelo" in session.prompt_lines()[0]
    assert session.guide_trail() is not None


def test_there_is_no_trail_while_the_player_hunts_for_the_angle() -> None:
    session, clock, _ = _session()
    layout = session.snapshots()[1].layouts[0]
    _stand(session, (layout.clue_pos.x, layout.clue_pos.z), layout.witness_pos)
    session.interact()
    _stand(session, (0.0, 18.0), layout.clue_pos)
    _wait(session, clock, TRAIL_AFTER_SEC + 3)
    assert session.guide_trail() is None

    skip_angle_hunt(session)
    _wait(session, clock, TRAIL_AFTER_SEC + 3)

    assert session.guide_trail()[:2] == (layout.witness_pos.x, layout.witness_pos.z)


def test_the_chevrons_lead_towards_the_goal_and_stop_short_of_it() -> None:
    chevrons = trail_chevrons((0.0, 0.0), (0.0, -20.0), 0.0)

    assert len(chevrons) == 5
    assert [z for _, z, _, _ in chevrons] == sorted((z for _, z, _, _ in chevrons), reverse=True)
    assert all(x == pytest.approx(0.0) and -17.5 < z < 0.0 for x, z, _, _ in chevrons)
    assert trail_chevrons((0.0, 0.0), (0.0, -3.0), 0.0) == []


def test_the_trail_stays_while_the_player_follows_it_from_the_wrong_scene() -> None:
    session, clock, _ = _session()
    _wait(session, clock, 1)
    later = session.snapshots()[1].layouts[1].clue_pos
    _stand(session, (later.x - 2.0, later.z), later)
    _wait(session, clock, 1)

    _stand(session, (0.0, -2.0), later)  # walking back, away from the wrong scene
    _wait(session, clock, 1)

    assert session.guide_trail()[2] == pytest.approx(1.0)
