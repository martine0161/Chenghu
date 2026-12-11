"""End-to-end Story Mode tests covering all key endings."""

import math

from modules.rumor.public import GameOutcome
from modules.world.public import Vec3
from session import GameSession
from shared.clock import FakeClock
from shared.testing import solve_angle

# A warning, a second believer, and then the witness is calmed down.
STUMBLE = [2, 2, 1, 1]


def _walk_to(
    session: GameSession, clock: FakeClock, target_x: float, target_z: float, reach: float = 1.5
) -> None:
    for _ in range(180):
        _, world_snap = session.snapshots()
        px, pz = world_snap.player.pos.x, world_snap.player.pos.z
        dx, dz = target_x - px, target_z - pz
        if math.hypot(dx, dz) <= reach:
            return
        desired_yaw = math.degrees(math.atan2(dx, dz)) % 360.0
        dyaw = desired_yaw - world_snap.player.yaw_deg
        clock.advance(0.1)
        session.step(forward=1.0, dyaw=dyaw)


def _interrogate(session: GameSession, clock: FakeClock, index: int, answers: list[int]) -> None:
    """Examine the clue of a scene, talk to its witness and press the given keys."""
    layout = session.snapshots()[1].layouts[index]
    _walk_to(session, clock, layout.clue_pos.x, layout.clue_pos.z)
    session.interact()
    if layout.sector_id not in session.solved_scenes():
        # Walk to the angle and look at the proof until the pieces fit.
        session.dismiss_clue_card()
        _walk_to(session, clock, layout.view_pos.x, layout.view_pos.z, reach=0.4)
        solve_angle(session, clock, layout.sector_id)
    _walk_to(session, clock, layout.witness_pos.x, layout.witness_pos.z)
    session.interact()
    for answer in answers:
        clock.advance(1.1)
        session.choose_dialogue_option(answer)


def _release_tiger(session: GameSession, clock: FakeClock) -> None:
    """Stumble with the first witness, then fail the second one."""
    _interrogate(session, clock, 0, STUMBLE)
    _interrogate(session, clock, 1, [2])


def _release_tiger_without_debunking(session: GameSession, clock: FakeClock) -> None:
    clock.advance(181.0)  # three idle minutes convince someone
    session.step()
    _interrogate(session, clock, 0, [2, 2])


def _reach_open_gate(session: GameSession, clock: FakeClock) -> None:
    world = session.snapshots()[1]
    world.tiger.chase_elapsed_sec = 30.0
    session._world.teleport_player(Vec3(world.gate_pos.x, 1.7, world.max_z))
    clock.advance(0.1)
    session.step()


def _outcome(session: GameSession) -> GameOutcome:
    return session.snapshots()[0].outcome


def test_e2e_story_full_victory() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, started=False)
    session.start()
    clock.advance(3.0)
    session.step()
    session.interact()  # Stand up from awakening
    session.toggle_fear_vision()

    for index in range(3):
        _interrogate(session, clock, index, [1, 1])

    assert _outcome(session) == GameOutcome.VICTORY_FULL
    assert session.ending_summary()[0].startswith("GANASTE")


def test_e2e_a_counted_mistake_gives_a_bitter_victory_that_names_it() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)

    _interrogate(session, clock, 0, [2, 2, 1, 1])  # a warning, a mistake, then recover
    for index in (1, 2):
        _interrogate(session, clock, index, [1, 1])

    assert session.snapshots()[0].belief_voices == 2
    assert _outcome(session) == GameOutcome.VICTORY_BITTER
    assert any("la vendedora de sedas" in line for line in session.ending_summary())


def test_e2e_third_mistake_releases_the_tiger_and_standing_still_is_death() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)

    _release_tiger(session, clock)

    assert _outcome(session) == GameOutcome.CLIMAX_CHASE
    assert session.active_dialogue is None
    assert session.prompt_lines() == []
    for _ in range(150):
        clock.advance(0.1)
        session.step()

    assert _outcome(session) == GameOutcome.DEFEAT_CAUGHT
    assert session.ending_summary()[0] == "PERDISTE porque el tigre te alcanzó."


def test_e2e_escaping_after_debunking_someone_is_a_bitter_victory() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)

    _release_tiger(session, clock)
    assert _outcome(session) == GameOutcome.CLIMAX_CHASE
    _reach_open_gate(session, clock)

    assert _outcome(session) == GameOutcome.VICTORY_BITTER


def test_e2e_escaping_without_debunking_anyone_is_a_defeat() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)

    _release_tiger_without_debunking(session, clock)
    _reach_open_gate(session, clock)

    assert _outcome(session) == GameOutcome.DEFEAT_CAUGHT
    assert "la mentira ganó" in session.ending_summary()[0]


def test_e2e_story_timeout_at_300_seconds() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)

    # Debunk scene 1 at t=110s to reset the stall timer, then let 300s expire
    clock.advance(110.0)
    session.step()
    _interrogate(session, clock, 0, [1, 1])
    clock.advance(200.0)
    session.step()

    assert _outcome(session) == GameOutcome.DEFEAT_TIMEOUT
    assert "5 minutos" in session.ending_summary()[0]


def test_e2e_the_chase_never_pushes_the_match_past_five_minutes() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)
    clock.advance(110.0)
    session.step()
    _interrogate(session, clock, 0, STUMBLE)
    clock.advance(150.0)  # little time left
    session.step()
    _interrogate(session, clock, 1, [2, 2])

    rumor = session.snapshots()[0]
    assert rumor.outcome == GameOutcome.CLIMAX_CHASE
    assert 0 < rumor.climax_remaining_sec <= rumor.remaining_sec + 0.01 < 14.0

    # Nobody gets caught here: the clock simply runs out.
    clock.advance(rumor.remaining_sec + 1.0)
    session._world.snapshot().tiger.windup_sec = 99.0
    session.step()

    assert _outcome(session) == GameOutcome.DEFEAT_TIMEOUT
    assert "5 minutos" in session.ending_summary()[0]


def test_e2e_a_chase_that_lasts_too_long_does_not_claim_a_catch() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)
    _release_tiger(session, clock)
    session.snapshots()[1].tiger.windup_sec = 99.0

    clock.advance(30.0)
    session.step()

    assert _outcome(session) == GameOutcome.DEFEAT_CAUGHT
    assert session.ending_summary()[0] == "PERDISTE porque no llegaste al portón a tiempo."


def test_e2e_mistakes_with_two_witnesses_are_both_told() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)
    _release_tiger(session, clock)
    _reach_open_gate(session, clock)

    reasons = session.ending_summary()[1:]

    assert reasons == [
        "El rumor creció porque respondiste mal a la vendedora de sedas.",
        "El rumor creció porque respondiste mal al muchacho del callejón.",
    ]
