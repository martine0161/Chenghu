"""End-to-end Story Mode tests covering all key endings."""

import math

from modules.rumor.public import GameOutcome
from session import GameSession
from shared.clock import FakeClock


def _walk_to(session: GameSession, clock: FakeClock, target_x: float, target_z: float) -> None:
    for _ in range(180):
        _, world_snap = session.snapshots()
        px, _, pz = world_snap.player.pos.x, world_snap.player.pos.y, world_snap.player.pos.z
        dx, dz = target_x - px, target_z - pz
        if math.hypot(dx, dz) <= 1.5:
            return
        desired_yaw = math.degrees(math.atan2(dx, dz)) % 360.0
        dyaw = desired_yaw - world_snap.player.yaw_deg
        clock.advance(0.1)
        session.step(forward=1.0, dyaw=dyaw)


def test_e2e_story_full_victory() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, started=False)
    session.start()
    clock.advance(3.0)
    session.step()
    session.interact()  # Stand up from awakening
    session.toggle_fear_vision()

    _, world_snap = session.snapshots()
    for layout in world_snap.layouts:
        _walk_to(session, clock, layout.clue_pos.x, layout.clue_pos.z)
        session.interact()
        _walk_to(session, clock, layout.witness_pos.x, layout.witness_pos.z)
        session.interact()
        session.choose_dialogue_option(1)

    assert session.snapshots()[0].outcome == GameOutcome.VICTORY_FULL


def test_e2e_story_bitter_victory() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)
    _, world_snap = session.snapshots()

    # Fail scene 1 (panic -> 2/3), resolve scenes 2 & 3
    _walk_to(session, clock, world_snap.layouts[0].witness_pos.x, world_snap.layouts[0].witness_pos.z)
    session.interact()
    session.choose_dialogue_option(2)

    for layout in world_snap.layouts[1:]:
        _walk_to(session, clock, layout.clue_pos.x, layout.clue_pos.z)
        session.interact()
        _walk_to(session, clock, layout.witness_pos.x, layout.witness_pos.z)
        session.interact()
        session.choose_dialogue_option(1)

    rumor_snap, _ = session.snapshots()
    assert rumor_snap.belief_voices == 2
    assert rumor_snap.outcome == GameOutcome.VICTORY_BITTER


def test_e2e_story_three_voices_defeat_caught() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)
    _, world_snap = session.snapshots()

    for layout in world_snap.layouts[:2]:
        _walk_to(session, clock, layout.witness_pos.x, layout.witness_pos.z)
        session.interact()
        session.choose_dialogue_option(1)  # Without clue -> panic!

    assert session.snapshots()[0].outcome == GameOutcome.CLIMAX_CHASE
    for _ in range(150):
        clock.advance(0.1)
        session.step()
        if session.snapshots()[0].outcome == GameOutcome.DEFEAT_CAUGHT:
            break

    assert session.snapshots()[0].outcome == GameOutcome.DEFEAT_CAUGHT


def test_e2e_story_climax_escape_to_gate_yields_bitter_victory() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)
    _, world_snap = session.snapshots()

    for layout in world_snap.layouts[:2]:
        _walk_to(session, clock, layout.witness_pos.x, layout.witness_pos.z)
        session.interact()
        session.choose_dialogue_option(2)  # Panic -> reaches 3/3 -> CLIMAX_CHASE

    assert session.snapshots()[0].outcome == GameOutcome.CLIMAX_CHASE
    _walk_to(session, clock, world_snap.gate_pos.x, world_snap.gate_pos.z)
    assert session.snapshots()[0].outcome == GameOutcome.VICTORY_BITTER


def test_e2e_story_timeout_at_300_seconds() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)
    _, world_snap = session.snapshots()

    # Debunk scene 1 at t=110s to reset stall timer, then let 300s expire
    clock.advance(110.0)
    session.step()
    _walk_to(session, clock, world_snap.layouts[0].clue_pos.x, world_snap.layouts[0].clue_pos.z)
    session.interact()
    _walk_to(session, clock, world_snap.layouts[0].witness_pos.x, world_snap.layouts[0].witness_pos.z)
    session.interact()
    session.choose_dialogue_option(1)

    clock.advance(200.0)
    session.step()
    assert session.snapshots()[0].outcome == GameOutcome.DEFEAT_TIMEOUT
