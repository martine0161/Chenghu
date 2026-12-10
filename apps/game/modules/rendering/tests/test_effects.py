"""Live graphics toggles and the delayed ending panel."""

import moderngl
import numpy as np
import pygame
import pytest
from modules.rendering.infrastructure.effects import EFFECTS, GraphicsSettings, ending_fade
from modules.rendering.public import ModernGLStoryRenderer
from session import GameSession
from shared.clock import FakeClock


def test_ending_panel_waits_before_covering_the_scene() -> None:
    assert ending_fade(0.0) == 0.0
    assert ending_fade(2.9) == 0.0
    assert 0.0 < ending_fade(3.5) < 1.0
    assert ending_fade(10.0) == 1.0


def test_function_keys_flip_one_effect_and_show_the_legend() -> None:
    settings = GraphicsSettings()
    assert settings.legend(now=0.0) == []

    assert settings.toggle("F4", now=10.0)

    assert not settings.bloom
    assert settings.shadows
    assert len(settings.legend(now=12.0)) == len(EFFECTS)
    assert settings.legend(now=60.0) == []


def test_other_keys_are_not_consumed() -> None:
    settings = GraphicsSettings()
    assert not settings.toggle("F3", now=0.0)
    assert not settings.toggle("E", now=0.0)
    assert settings == GraphicsSettings()


def _frame(renderer: ModernGLStoryRenderer) -> np.ndarray:
    session = GameSession(clock=FakeClock(), started=True)
    rumor, world = session.snapshots()
    renderer.render(
        started=True,
        fear_vision=False,
        player_pos=(0.4, 1.75, 9.5),
        yaw_deg=180.0,
        pitch_deg=-12.0,
        roll_deg=0.0,
        belief_voices=1,
        remaining_sec=240.0,
        climax_remaining_sec=0.0,
        debunked_count=0,
        total_sectors=3,
        outcome="in_progress",
        sector_states={s.value: i.state.value for s, i in rumor.sectors.items()},
        layouts=[
            (
                l.sector_id,
                (l.lantern_pos.x, l.lantern_pos.y, l.lantern_pos.z),
                (l.clue_pos.x, l.clue_pos.y, l.clue_pos.z),
                (l.decoy_pos.x, l.decoy_pos.y, l.decoy_pos.z),
                (l.witness_pos.x, l.witness_pos.y, l.witness_pos.z),
            )
            for l in world.layouts
        ],
        walls=[(w.cx, w.cz, w.sx, w.sz, w.height) for w in world.walls],
        friend_pos=(world.friend_pos.x, world.friend_pos.y, world.friend_pos.z),
        gate_pos=(world.gate_pos.x, world.gate_pos.y, world.gate_pos.z),
        tiger_stage=1,
        tiger_pos=(world.tiger.pos.x, world.tiger.pos.y, world.tiger.pos.z),
        prompt_lines=[],
    )
    data = renderer.ctx.screen.read(components=3)
    return np.frombuffer(data, dtype=np.uint8).astype(np.int16)


def test_every_toggle_visibly_changes_the_frame(monkeypatch: pytest.MonkeyPatch) -> None:
    try:
        renderer = ModernGLStoryRenderer(width=320, height=240, hidden=True)
    except (pygame.error, moderngl.Error, RuntimeError) as exc:
        pytest.skip(f"No OpenGL 3.3 Core context available: {exc}")
    # Freeze animation so the only difference between frames is the effect.
    monkeypatch.setattr(pygame.time, "get_ticks", lambda: 5000)
    try:
        _frame(renderer)  # the zoom eases in over the first frames
        for _ in range(40):
            baseline = _frame(renderer)
        for _, attribute, _label in EFFECTS:
            setattr(renderer.settings, attribute, False)
            _frame(renderer)  # double buffering: read back the frame after the flip
            changed = np.count_nonzero(np.abs(_frame(renderer) - baseline) > 6)
            setattr(renderer.settings, attribute, True)
            _frame(renderer)
            assert changed > 50, f"turning off {attribute} changed nothing"
    finally:
        renderer.close()
        pygame.quit()
