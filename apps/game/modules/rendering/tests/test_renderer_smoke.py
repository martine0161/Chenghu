"""Headless smoke test for OpenGLStoryRenderer across game states and F3 debug mode."""

import pygame
import pytest
from modules.rendering.public import OpenGLStoryRenderer
from session import GameSession
from shared.clock import FakeClock


def test_opengl_renderer_smoke_across_states_and_debug_overlay() -> None:
    try:
        renderer = OpenGLStoryRenderer(width=320, height=240, hidden=True)
    except pygame.error as exc:
        pytest.skip(f"No OpenGL context available in test environment: {exc}")

    try:
        clock = FakeClock()
        session = GameSession(clock=clock, started=False)
        for started, fear, debug, outcome_override, stage_override in (
            (False, False, False, None, None),
            (True, False, False, None, None),
            (True, True, True, None, None),
            (True, False, False, "climax_chase", 3),
            (True, False, False, "victory_full", 1),
            (True, False, False, "victory_bitter", 2),
        ):
            if started and not session.started:
                session.start()
                session.interact()
            if fear != session.snapshots()[1].player.fear_vision:
                session.toggle_fear_vision()
            if debug != renderer.debug_mode:
                renderer.toggle_debug()
            rumor_snap, world_snap = session.snapshots()
            renderer.render(
                started=session.started,
                fear_vision=world_snap.player.fear_vision,
                player_pos=(
                    world_snap.player.pos.x,
                    world_snap.player.pos.y,
                    world_snap.player.pos.z,
                ),
                yaw_deg=world_snap.player.yaw_deg,
                pitch_deg=world_snap.player.pitch_deg,
                roll_deg=world_snap.player.roll_deg,
                belief_voices=stage_override or rumor_snap.belief_voices,
                remaining_sec=rumor_snap.remaining_sec,
                climax_remaining_sec=rumor_snap.climax_remaining_sec,
                debunked_count=rumor_snap.debunked_count,
                total_sectors=rumor_snap.total_sectors,
                outcome=outcome_override or rumor_snap.outcome.value,
                sector_states={
                    sid.value: info.state.value for sid, info in rumor_snap.sectors.items()
                },
                layouts=[
                    (
                        l.sector_id,
                        (l.lantern_pos.x, l.lantern_pos.y, l.lantern_pos.z),
                        (l.clue_pos.x, l.clue_pos.y, l.clue_pos.z),
                        (l.decoy_pos.x, l.decoy_pos.y, l.decoy_pos.z),
                        (l.witness_pos.x, l.witness_pos.y, l.witness_pos.z),
                    )
                    for l in world_snap.layouts
                ],
                walls=[(w.cx, w.cz, w.sx, w.sz, w.height) for w in world_snap.walls],
                friend_pos=(
                    world_snap.friend_pos.x,
                    world_snap.friend_pos.y,
                    world_snap.friend_pos.z,
                ),
                gate_pos=(world_snap.gate_pos.x, world_snap.gate_pos.y, world_snap.gate_pos.z),
                tiger_stage=stage_override or world_snap.tiger.stage,
                tiger_pos=(world_snap.tiger.pos.x, world_snap.tiger.pos.y, world_snap.tiger.pos.z),
                prompt_lines=session.prompt_lines(),
            )
    finally:
        renderer.close()
