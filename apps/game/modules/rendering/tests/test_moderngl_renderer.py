"""Unit tests for GLB 3D model loader and ModernGLStoryRenderer smoke test."""

from pathlib import Path

import moderngl
import numpy as np
import pygame
import pytest
from main import render_frame
from modules.rendering.infrastructure import moderngl_renderer
from modules.rendering.infrastructure.moderngl_renderer import MOON_LIGHT_DIR
from modules.rendering.infrastructure.shaders import SCENE_VERT
from modules.rendering.public import ModernGLStoryRenderer, load_glb_parts
from modules.rumor.public import SectorId
from pyglm import glm
from session import GameSession
from shared.clock import FakeClock

GLB_DIR = Path(__file__).resolve().parents[3] / "assets" / "models" / "glb"


def test_real_glb_models_load_and_normalize_cleanly() -> None:
    models = (
        (
            GLB_DIR
            / "threedassets-exotic-wildlife-hd-bengal-tiger-prowling-b1de9790"
            / "exotic-wildlife-hd-bengal-tiger-prowling-b1de9790.glb",
            1.55,
        ),
        (GLB_DIR / "grab3d-fish-market-stall" / "fish-market-stall-light.glb", 3.6),
        (GLB_DIR / "polyfork-chinese-octagonal-pagoda-e8d7aa" / "chinese-octagonal-pagoda-e8d7aa.glb", 16.5),
        (GLB_DIR / "grab3d-paper-lantern-red" / "paper-lantern-red.glb", 0.85),
        (GLB_DIR / "grab3d-market-cart" / "market-cart.glb", 2.1),
        (GLB_DIR / "grab3d-medieval-villager" / "medieval-villager-light.glb", 1.85),
        (GLB_DIR / "grab3d-judge" / "judge-light.glb", 1.92),
    )
    for path, height in models:
        parts = load_glb_parts(path, target_height=height)
        assert len(parts) >= 1
        total_verts = sum(p.vertices.shape[0] for p in parts)
        assert total_verts > 100
        min_y = min(float(p.vertices[:, 1].min()) for p in parts)
        max_y = max(float(p.vertices[:, 1].max()) for p in parts)
        assert abs(min_y) < 1e-3
        assert abs((max_y - min_y) - height) < 1e-2


def test_moderngl_renderer_smoke_across_states_and_interrogation() -> None:
    try:
        renderer = ModernGLStoryRenderer(width=320, height=240, hidden=True)
    except (pygame.error, moderngl.Error, RuntimeError) as exc:
        pytest.skip(f"No OpenGL 3.3 Core context available: {exc}")

    try:
        clock = FakeClock()
        session = GameSession(clock=clock, started=False)
        captured_means: list[float] = []
        for started, fear, dlg_sector, outcome_override, stage_override in (
            (False, False, None, None, None),
            (True, False, None, "awakening", 1),
            (True, True, "prejudice", "in_progress", 2),
            (True, False, None, "climax_chase", 3),
            (True, False, None, "victory_full", 1),
        ):
            if started and not session.started:
                session.start()
                session.interact()
            if fear != session.snapshots()[1].player.fear_vision:
                session.toggle_fear_vision()
            rumor_snap, world_snap = session.snapshots()
            prompts = (
                ["Escena 1: El Prejuicio", '"¡Vi rayas de tigre!"', "[1] Prueba | [2] Miedo"]
                if dlg_sector
                else session.prompt_lines()
            )
            for _ in range(2):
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
                    tiger_pos=(
                        world_snap.tiger.pos.x,
                        world_snap.tiger.pos.y,
                        world_snap.tiger.pos.z,
                    ),
                    prompt_lines=prompts,
                    active_dialogue_sector=dlg_sector,
                    has_nearby_target=bool(dlg_sector),
                )
            pixels = np.frombuffer(renderer.ctx.screen.read(components=3), dtype=np.uint8)
            assert int(pixels.max()) > 150, "Rendered frame appears blank/dark"
            assert float((pixels > 8).mean()) > 0.5, "Rendered frame has too few visible pixels"
            captured_means.append(float(pixels.mean()))

        assert max(captured_means) - min(captured_means) > 5.0, "States rendered identical frames"
    finally:
        renderer.close()
        pygame.quit()


def test_decimation_shrinks_characters_and_keeps_their_height() -> None:
    path = GLB_DIR / "grab3d-judge" / "judge-light.glb"
    full = load_glb_parts(path, target_height=1.92)
    light = load_glb_parts(path, target_height=1.92, detail_cell=0.016)

    full_count = sum(p.vertices.shape[0] for p in full)
    light_count = sum(p.vertices.shape[0] for p in light)
    assert 1000 < light_count < full_count * 0.4
    heights = np.concatenate([p.vertices[:, 1] for p in light])
    assert abs(float(heights.max() - heights.min()) - 1.92) < 0.05


def _hidden_renderer() -> ModernGLStoryRenderer:
    try:
        return ModernGLStoryRenderer(width=320, height=240, hidden=True)
    except (pygame.error, moderngl.Error, RuntimeError) as exc:
        pytest.skip(f"No OpenGL 3.3 Core context available: {exc}")


def test_particles_are_drawn_larger_than_a_pixel() -> None:
    renderer = _hidden_renderer()
    try:
        ctx = renderer.ctx
        target = ctx.simple_framebuffer((64, 64), components=4)
        target.use()
        target.clear(0.0, 0.0, 0.0, 1.0)
        ctx.disable(moderngl.DEPTH_TEST)
        identity = np.eye(4, dtype="f4").tobytes()
        prog = renderer._particle_prog
        prog["u_view"].write(identity)
        prog["u_proj"].write(identity)
        prog["u_time"].value = 0.0
        prog["u_color"].value = (1.0, 1.0, 1.0)
        # One particle in the middle of clip space.
        vbo = ctx.buffer(np.array([0.0, 0.0, 0.0, 0.0], dtype="f4").tobytes())
        ctx.vertex_array(prog, [(vbo, "3f 1f", "in_pos", "in_phase")]).render(moderngl.POINTS)

        pixels = np.frombuffer(target.read(components=4), dtype=np.uint8).reshape(64, 64, 4)

        assert int((pixels[:, :, 0] > 0).sum()) > 4
    finally:
        renderer.close()


def test_the_visible_moon_is_where_the_shadows_come_from() -> None:
    renderer = _hidden_renderer()
    try:
        session = GameSession(clock=FakeClock(), skip_awakening=True)
        render_frame(renderer, session, paused=False)

        assert renderer._sky_prog["u_moon_dir"].value == pytest.approx(MOON_LIGHT_DIR)
    finally:
        renderer.close()


def test_story_characters_leave_the_stage_when_the_tiger_is_real(monkeypatch: pytest.MonkeyPatch) -> None:
    renderer = _hidden_renderer()
    try:
        session = GameSession(clock=FakeClock(), skip_awakening=True)
        world = session.snapshots()[1]
        story = {(p.x, p.z) for p in (world.friend_pos, *(l.witness_pos for l in world.layouts))}
        drawn: set[tuple[float, float]] = set()
        monkeypatch.setattr(renderer, "_draw_character", lambda x, z, **_: drawn.add((x, z)))

        render_frame(renderer, session, paused=False)
        assert story <= drawn

        drawn.clear()
        session._rumor.make_mistake("a")
        session._rumor.make_mistake("b")
        render_frame(renderer, session, paused=False)

        assert not story & drawn
    finally:
        renderer.close()


def test_normals_stay_perpendicular_when_a_model_is_squashed() -> None:
    renderer = _hidden_renderer()
    try:
        ctx = renderer.ctx
        prog = ctx.program(vertex_shader=SCENE_VERT, varyings=["v_normal"])
        squash = np.diag([1.0, 1.0, 0.5, 1.0]).astype("f4")
        prog["u_model"].write(squash.tobytes())
        slope = 2.0**-0.5
        vbo = ctx.buffer(np.array([0.0, slope, slope], dtype="f4").tobytes())
        vao = ctx.vertex_array(prog, [(vbo, "3f", "in_norm")])
        out = ctx.buffer(reserve=12)

        vao.transform(out, vertices=1)

        # A 45 degree slope squashed along z gets steeper, so its normal leans to z.
        assert np.frombuffer(out.read(), dtype="f4") == pytest.approx([0.0, 0.4472, 0.8944], abs=1e-3)
    finally:
        renderer.close()


def test_the_reflection_is_lit_from_the_mirrored_camera(monkeypatch: pytest.MonkeyPatch) -> None:
    renderer = _hidden_renderer()
    try:
        session = GameSession(clock=FakeClock(), skip_awakening=True)
        seen: dict[bool, tuple[float, ...]] = {}
        original = renderer._draw_claw_wall

        def spy(ticks_s: float, **kwargs) -> None:
            if not renderer._shadow_pass:
                seen[renderer._reflection_pass] = renderer._scene_prog["u_cam_pos"].value
            original(ticks_s, **kwargs)

        monkeypatch.setattr(renderer, "_draw_claw_wall", spy)

        render_frame(renderer, session, paused=False)

        x, y, z = seen[False]
        assert seen[True] == pytest.approx((x, -y, z))
    finally:
        renderer.close()


def test_the_see_through_tiger_casts_no_solid_shadow(monkeypatch: pytest.MonkeyPatch) -> None:
    renderer = _hidden_renderer()
    try:
        session = GameSession(clock=FakeClock(), skip_awakening=True)
        session._rumor.make_mistake("a")
        passes: list[bool] = []
        original = renderer._draw_mesh_parts

        def spy(parts, model, **kwargs) -> None:
            if kwargs.get("tint", (1, 1, 1, 1))[3] < 1.0:
                passes.append(renderer._shadow_pass)
            original(parts, model, **kwargs)

        monkeypatch.setattr(renderer, "_draw_mesh_parts", spy)

        render_frame(renderer, session, paused=False)

        assert passes
        assert not any(passes)
    finally:
        renderer.close()


def test_every_story_character_looks_different(monkeypatch: pytest.MonkeyPatch) -> None:
    renderer = _hidden_renderer()
    try:
        session = GameSession(clock=FakeClock(), skip_awakening=True)
        world = session.snapshots()[1]
        story = {(p.x, p.z) for p in (world.friend_pos, *(l.witness_pos for l in world.layouts))}
        looks: dict[tuple[float, float], str | None] = {}

        def spy(x: float, z: float, **kwargs) -> None:
            if (x, z) in story:
                looks[(x, z)] = kwargs.get("costume")

        monkeypatch.setattr(renderer, "_draw_character", spy)

        render_frame(renderer, session, paused=False)

        assert len(looks) == 4
        assert len(set(looks.values())) == 4
    finally:
        renderer.close()


@pytest.mark.parametrize(("debunked", "casts_claw"), [(False, True), (True, False)])
def test_the_claw_shadow_disappears_once_it_is_explained(
    monkeypatch: pytest.MonkeyPatch, debunked: bool, casts_claw: bool
) -> None:
    renderer = _hidden_renderer()
    try:
        session = GameSession(clock=FakeClock(), skip_awakening=True)
        if debunked:
            session._rumor.inspect_clue(SectorId.CONDEMNATION)
            session._rumor.confront_witness(SectorId.CONDEMNATION, present_evidence=True)
        calls: list[float] = []
        original = moderngl_renderer.claw_strokes

        def spy(ticks_s: float):
            calls.append(ticks_s)
            return original(ticks_s)

        monkeypatch.setattr(moderngl_renderer, "claw_strokes", spy)

        render_frame(renderer, session, paused=False)

        assert bool(calls) is casts_claw
    finally:
        renderer.close()


def _street_pixels(renderer: ModernGLStoryRenderer, session: GameSession) -> np.ndarray:
    """The middle of the screen, where the HUD never draws."""
    render_frame(renderer, session, paused=False)
    raw = np.frombuffer(renderer.ctx.screen.read(components=3), dtype=np.uint8)
    frame = raw.reshape(renderer.height, renderer.width, 3)
    return frame[renderer.height // 4 : renderer.height * 3 // 4].astype(np.int16)


def test_the_3d_geometry_reaches_the_screen(monkeypatch: pytest.MonkeyPatch) -> None:
    renderer = _hidden_renderer()
    try:
        session = GameSession(clock=FakeClock(), skip_awakening=True)
        full = _street_pixels(renderer, session)
        monkeypatch.setattr(renderer, "_emit", lambda mesh, model: None)

        sky_only = _street_pixels(renderer, session)

        changed = (np.abs(full - sky_only).max(axis=2) > 25).mean()
        assert changed > 0.5, f"only {changed:.0%} of the view comes from 3D geometry"
    finally:
        renderer.close()


def test_a_lantern_behind_a_surface_adds_no_shine() -> None:
    renderer = _hidden_renderer()
    try:
        render_frame(renderer, GameSession(clock=FakeClock(), skip_awakening=True), paused=False)
        prog = renderer._scene_prog
        target = renderer.ctx.simple_framebuffer((64, 64), components=3)
        target.use()
        # Looking almost along the top of a slab, with the light just under it on the
        # far side: the half vector points up although the light cannot reach the top.
        eye = glm.vec3(0.0, 8.7, 4.0)
        centre = glm.vec3(0.0, 8.0, 0.0)
        view = glm.lookAt(eye, centre, glm.vec3(0, 1, 0))
        projection = glm.perspective(glm.radians(8.0), 1.0, 0.1, 50.0)
        prog["u_view"].write(moderngl_renderer._mat4_bytes(view))
        prog["u_proj"].write(moderngl_renderer._mat4_bytes(projection))
        prog["u_cam_pos"].value = tuple(eye)
        prog["u_light_pos"].value = [(0.0, 7.6, -4.0)] * 3
        prog["u_light_col"].value = [(1.0, 1.0, 1.0)] * 3

        def top_of_the_slab(lights: int) -> bytes:
            prog["u_lights_on"].value = lights
            target.clear(0.0, 0.0, 0.0)
            renderer.ctx.enable(moderngl.DEPTH_TEST)
            renderer._draw_box(0.0, 7.9, 0.0, 6.0, 0.2, 6.0, (0.4, 0.4, 0.4, 1.0))
            return target.read(viewport=(32, 32, 1, 1), components=3)

        assert top_of_the_slab(1) == top_of_the_slab(0)
    finally:
        renderer.close()


def test_shadow_depths_are_never_blended_before_comparing() -> None:
    renderer = _hidden_renderer()
    try:
        assert renderer._shadow_tex.filter == (moderngl.NEAREST, moderngl.NEAREST)
    finally:
        renderer.close()
