"""Helpers that drive a session in tests."""

from __future__ import annotations

from modules.rumor.public import SectorId, SectorState
from modules.world.public import Vec3


def solve_angle(session, clock, sector_id: str) -> None:
    """Stand on the right angle of an examined proof and watch the reveal."""
    layout = next(l for l in session.snapshots()[1].layouts if l.sector_id == sector_id)
    session.dismiss_clue_card()
    session._world.look_from(layout)
    for _ in range(100):
        if sector_id in session.solved_scenes():
            return
        clock.advance(0.2)
        session.step()
    raise AssertionError(f"the pieces of {sector_id} never locked")


def examine_and_understand(session, clock, layout) -> None:
    """Examine a proof, see it from the right angle, and come back to it."""
    session._world.teleport_player(Vec3(layout.clue_pos.x, 1.7, layout.clue_pos.z))
    session.dismiss_clue_card()
    session.interact()
    solve_angle(session, clock, layout.sector_id)


def skip_angle_hunt(session) -> None:
    """For tests about something else: every proof counts as already understood."""
    session._solved.update(SectorId)


def open_sector(session, sector_id: str) -> None:
    """For tests about a later scene: the ones before it count as already debunked."""
    sectors = session.snapshots()[0].sectors
    for earlier in SectorId:
        if earlier.value == sector_id:
            return
        sectors[earlier].state = SectorState.DEBUNKED
