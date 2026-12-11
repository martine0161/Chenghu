"""ModernGL (OpenGL 3.3 Core) 3D Story Renderer with GLSL shaders, .glb meshes, FBO bloom & UI."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

import moderngl
import numpy as np
import pygame
from PIL import Image
from pyglm import glm

from .bloom import BloomChain
from .city_gate import (
    DOOR_HEIGHT,
    DOOR_OPEN_DEG,
    DOOR_WIDTH,
    GATE_Z,
    door_swing,
)
from .claw_shadow import WALL_HEIGHT, WALL_WIDTH, WALL_Z, claw_strokes
from .clue_art import draw_clue_card
from .clue_props import PROP_SCALE, PROP_TURN, build_clue_props
from .costumes import COSTUMES, SHAPES, lathe_vertices
from .effects import GraphicsSettings, ending_fade
from .ending_scene import ENDED, ending_shot
from .glb_loader import load_glb_parts
from .hud_panels import (
    PROVERB,
    Fonts,
    draw_angle_meter,
    draw_chase,
    draw_flash,
    draw_interrogation,
    draw_rules_card,
    ending_copy,
)
from .illusion import Illusion, Shard, build_illusion, scatter, transition, viewing_basis
from .marker import HEIGHT, LISTEN_RGB, READY_RGB, diamond_vertices, marker_scale
from .objective import next_objective
from .rain import BOX, RAIN_FRAG, RAIN_VERT, STREAK, rain_vertices
from .scenery import GARLAND_ROWS, build_town, rope_points
from .screen import fit_viewport
from .shaders import (
    MAX_BLOBS,
    SCENE_FRAG,
    SCENE_VERT,
    SHADOW_FRAG,
    SHADOW_VERT,
)
from .signs import BOARD_HEIGHT, BOARD_WIDTH, Sign, paint_sign, place_signs
from .sky import SKY_FRAG, SKY_VERT
from .text import fit_text, wrap_text
from .trail import trail_chevrons
from .views import HudView, TownspersonView, ViewpointView

ASSETS_DIR = Path(__file__).resolve().parents[3] / "assets"
GLB_DIR = ASSETS_DIR / "models" / "glb"
IMG_DIR = ASSETS_DIR / "images"
PORTRAIT_DIR = IMG_DIR / "portraits"

STATE_COLORS: dict[str, tuple[float, float, float]] = {
    "pending": (1.0, 0.68, 0.22),
    "clue_found": (0.98, 0.96, 0.45),
    "debunked": (0.22, 0.90, 0.98),
    "panicked": (1.0, 0.18, 0.20),
}

AURA_RGB: dict[str, tuple[float, float, float]] = {
    "prejudice": (1.0, 0.84, 0.20),
    "gossip": (1.0, 0.22, 0.24),
    "condemnation": (0.76, 0.30, 1.0),
    "friend": (0.25, 0.85, 0.95),
}

SECTOR_LABELS_ES: dict[str, str] = {
    "prejudice": "PUESTO DE SEDAS",
    "gossip": "CALLEJÓN DE VASIJAS",
    "condemnation": "PLAZA DE LA PAGODA",
}

WITNESS_NAMES_ES: dict[str, str] = {
    "prejudice": "la vendedora de sedas",
    "gossip": "el muchacho del callejón",
    "condemnation": "la magistrada de la plaza",
}

PARTICLE_VERT = """
#version 330 core
in vec3 in_pos;
in float in_phase;
uniform mat4 u_view;
uniform mat4 u_proj;
uniform float u_time;
out float v_alpha;
void main() {
    vec3 p = in_pos;
    p.y += mod(u_time * 0.45 + in_phase * 5.0, 7.0);
    p.x += sin(u_time * 0.8 + in_phase * 12.0) * 0.35;
    vec4 vp = u_view * vec4(p, 1.0);
    gl_Position = u_proj * vp;
    gl_PointSize = clamp(26.0 / max(-vp.z, 1.0), 2.0, 9.0);
    v_alpha = 0.35 + 0.45 * sin(u_time * 2.2 + in_phase * 6.2831);
}
"""

PARTICLE_FRAG = """
#version 330 core
in float v_alpha;
uniform vec3 u_color;
out vec4 f_color;
void main() {
    float d = length(gl_PointCoord - vec2(0.5));
    if (d > 0.5) discard;
    float soft = smoothstep(0.5, 0.05, d);
    f_color = vec4(u_color * 1.5, soft * v_alpha);
}
"""

POST_VERT = """
#version 330 core
in vec2 in_pos;
in vec2 in_uv;
out vec2 v_uv;
void main() {
    v_uv = in_uv;
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

POST_FRAG = """
#version 330 core
in vec2 v_uv;
uniform sampler2D u_scene;
uniform float u_time;
uniform float u_fear_vision;
uniform float u_dizzy;
uniform float u_panic;
uniform sampler2D u_bloom;
uniform float u_bloom_strength;
uniform int u_tonemap;
out vec4 f_color;

void main() {
    vec2 uv = v_uv;
    vec2 centered = uv - 0.5;
    float dist = length(centered);

    // Dizzy sway + soft blur during awakening
    if (u_dizzy > 0.01) {
        uv += vec2(sin(u_time * 3.0 + uv.y * 8.0), cos(u_time * 2.4)) * 0.008 * u_dizzy;
    }

    // Chromatic aberration when Fear Vision or panic is active
    float chroma = (0.0038 * u_fear_vision + 0.002 * u_panic) * dist;
    vec3 col;
    col.r = texture(u_scene, uv + vec2(chroma, 0.0)).r;
    col.g = texture(u_scene, uv).g;
    col.b = texture(u_scene, uv - vec2(chroma, 0.0)).b;

    if (u_dizzy > 0.01) {
        vec3 blur = (
            texture(u_scene, uv + vec2(0.004, 0.003) * u_dizzy).rgb
            + texture(u_scene, uv - vec2(0.004, 0.003) * u_dizzy).rgb
        ) * 0.5;
        col = mix(col, blur, 0.55 * u_dizzy);
    }

    // Multi-pass bloom around lanterns, windows, auras & tiger eyes
    col += texture(u_bloom, uv).rgb * u_bloom_strength * (1.0 + 0.4 * u_fear_vision);

    // Fear Vision indigo tint + radial scan pulse
    if (u_fear_vision > 0.01) {
        float pulse = 0.5 + 0.5 * sin(dist * 18.0 - u_time * 4.0);
        col = mix(col, col * vec3(0.75, 0.85, 1.35) + vec3(0.02, 0.03, 0.09) * pulse, 0.45 * u_fear_vision);
    }

    // Dynamic vignette (dark moody -> pulsing crimson under panic)
    float vig = smoothstep(0.88, 0.25, dist);
    col *= mix(0.42, 1.0, vig);
    if (u_panic > 0.01) {
        float beat = 0.5 + 0.5 * sin(u_time * (5.5 + u_panic * 4.0));
        float edge = smoothstep(0.32, 0.82, dist);
        col = mix(col, vec3(0.72, 0.04, 0.06), edge * u_panic * (0.28 + 0.22 * beat));
    }

    // ACES Filmic tone mapping
    if (u_tonemap == 1) {
        col = (col * (2.51 * col + 0.03)) / (col * (2.43 * col + 0.59) + 0.14);
    }
    f_color = vec4(clamp(col, 0.0, 1.0), 1.0);
}
"""

HUD_FRAG = """
#version 330 core
in vec2 v_uv;
uniform sampler2D u_hud;
out vec4 f_color;
void main() {
    f_color = texture(u_hud, v_uv);
}
"""


def _mat4_bytes(m: glm.mat4) -> bytes:
    """Convert PyGLM mat4 to OpenGL column-major float32 bytes."""
    return bytes(glm.transpose(m))


SHADOW_SIZE = 2048
CROWD_TINTS = (
    (0.75, 0.85, 1.15, 1.0),
    (1.15, 0.80, 0.70, 1.0),
    (0.80, 1.05, 0.80, 1.0),
    (1.10, 1.00, 0.70, 1.0),
    (0.95, 0.75, 1.10, 1.0),
    (0.70, 0.95, 1.00, 1.0),
)
BARREL_SPOTS = ((5.1, 8.2), (-4.9, -4.5), (4.8, -10.0), (-5.2, -16.8), (5.0, -17.5))
# Shared by the sky and the shadows, so the moon on screen is the light source.
MOON_LIGHT_DIR = (0.24, 0.36, -0.90)


@dataclass
class _Mesh:
    """One vertex buffer bound to both the lit and the shadow-map programs."""

    lit: moderngl.VertexArray
    shadow: moderngl.VertexArray


@dataclass
class _GpuPart:
    vao: _Mesh
    texture: moderngl.Texture | None
    base_color: tuple[float, float, float, float]


def _make_box_vertices(sx: float, sy: float, sz: float) -> np.ndarray:
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    faces = [
        ((0, 0, 1), [(-hx, -hy, hz, 0, 0), (hx, -hy, hz, 1, 0), (hx, hy, hz, 1, 1), (-hx, hy, hz, 0, 1)]),
        ((0, 0, -1), [(hx, -hy, -hz, 0, 0), (-hx, -hy, -hz, 1, 0), (-hx, hy, -hz, 1, 1), (hx, hy, -hz, 0, 1)]),
        ((-1, 0, 0), [(-hx, -hy, -hz, 0, 0), (-hx, -hy, hz, 1, 0), (-hx, hy, hz, 1, 1), (-hx, hy, -hz, 0, 1)]),
        ((1, 0, 0), [(hx, -hy, hz, 0, 0), (hx, -hy, -hz, 1, 0), (hx, hy, -hz, 1, 1), (hx, hy, hz, 0, 1)]),
        ((0, 1, 0), [(-hx, hy, hz, 0, 0), (hx, hy, hz, 1, 0), (hx, hy, -hz, 1, 1), (-hx, hy, -hz, 0, 1)]),
        ((0, -1, 0), [(-hx, -hy, -hz, 0, 0), (hx, -hy, -hz, 1, 0), (hx, -hy, hz, 1, 1), (-hx, -hy, hz, 0, 1)]),
    ]
    rows: list[tuple[float, ...]] = []
    for (nx, ny, nz), q in faces:
        for idx in (0, 1, 2, 0, 2, 3):
            px, py, pz, u, v = q[idx]
            rows.append((px, py, pz, float(nx), float(ny), float(nz), float(u), float(v)))
    return np.asarray(rows, dtype=np.float32)


def _make_plane_vertices(w: float, d: float) -> np.ndarray:
    hw, hd = w * 0.5, d * 0.5
    pts = [
        (-hw, 0.0, hd, 0.0, 1.0, 0.0, 0.0, 0.0),
        (hw, 0.0, hd, 0.0, 1.0, 0.0, 1.0, 0.0),
        (hw, 0.0, -hd, 0.0, 1.0, 0.0, 1.0, 1.0),
        (-hw, 0.0, hd, 0.0, 1.0, 0.0, 0.0, 0.0),
        (hw, 0.0, -hd, 0.0, 1.0, 0.0, 1.0, 1.0),
        (-hw, 0.0, -hd, 0.0, 1.0, 0.0, 0.0, 1.0),
    ]
    return np.asarray(pts, dtype=np.float32)


def shadow_matrix(center_z: float) -> glm.mat4:
    """Orthographic view from the moon over 60 m of street around `center_z`.

    The area follows the player in whole shadow texels, so edges do not shimmer.
    """
    to_moon = glm.normalize(glm.vec3(*MOON_LIGHT_DIR))
    view = glm.lookAt(to_moon * 60.0, glm.vec3(0.0), glm.vec3(0, 1, 0))
    center = view * glm.vec4(0.0, 0.0, center_z, 1.0)
    texel = 60.0 / SHADOW_SIZE
    x = math.floor(center.x / texel) * texel
    y = math.floor(center.y / texel) * texel
    depth = -center.z
    return glm.ortho(x - 30.0, x + 30.0, y - 30.0, y + 30.0, depth - 50.0, depth + 60.0) * view


class ModernGLStoryRenderer:
    """OpenGL 3.3 Core Story Mode renderer with GLB models, FBO post-FX, and illustrated UI."""

    def __init__(
        self, width: int = 1280, height: int = 720, *, hidden: bool = False
    ) -> None:
        self.width = width
        self.height = height
        self.debug_mode = False
        self.settings = GraphicsSettings()
        self._ending_since: float | None = None
        self._paused = False
        self._hidden = hidden
        self._fullscreen = False
        self._cursor_grabbed = False
        self._fov = 70.0
        self._dialogue_reveal = 0.0
        self._last_dialogue_key = ""

        pygame.init()
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
        pygame.display.gl_set_attribute(
            pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE
        )
        flags = pygame.DOUBLEBUF | pygame.OPENGL | (pygame.HIDDEN if hidden else 0)
        pygame.display.set_mode((width, height), flags)
        pygame.display.set_caption("CHENGHU — Tres personas hacen un tigre")

        self.ctx = moderngl.create_context()
        # PROGRAM_POINT_SIZE lets the particle shader size its points.
        self.ctx.enable(moderngl.DEPTH_TEST | moderngl.BLEND | moderngl.PROGRAM_POINT_SIZE)
        self.ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)

        self._scene_prog = self.ctx.program(vertex_shader=SCENE_VERT, fragment_shader=SCENE_FRAG)
        self._particle_prog = self.ctx.program(
            vertex_shader=PARTICLE_VERT, fragment_shader=PARTICLE_FRAG
        )
        self._post_prog = self.ctx.program(vertex_shader=POST_VERT, fragment_shader=POST_FRAG)
        self._rain_prog = self.ctx.program(vertex_shader=RAIN_VERT, fragment_shader=RAIN_FRAG)
        self._rain_vao = self.ctx.vertex_array(
            self._rain_prog,
            [(self.ctx.buffer(rain_vertices().tobytes()), "3f 1f", "in_seed", "in_tail")],
        )
        self._sign_textures: dict[str, moderngl.Texture] = {}
        self._sign_quad: _Mesh | None = None
        self._diamond: _Mesh | None = None
        self._hud_prog = self.ctx.program(vertex_shader=POST_VERT, fragment_shader=HUD_FRAG)

        self._sky_prog = self.ctx.program(vertex_shader=SKY_VERT, fragment_shader=SKY_FRAG)

        self._shadow_prog = self.ctx.program(vertex_shader=SHADOW_VERT, fragment_shader=SHADOW_FRAG)
        self._shadow_tex = self.ctx.depth_texture((SHADOW_SIZE, SHADOW_SIZE))
        self._shadow_tex.compare_func = ""
        # The shader compares raw depths itself: blending them first gives wrong edges.
        self._shadow_tex.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self._shadow_tex.repeat_x = False
        self._shadow_tex.repeat_y = False
        self._shadow_fbo = self.ctx.framebuffer(depth_attachment=self._shadow_tex)
        self._shadow_pass = False

        # Offscreen FBO for Bloom / Fear Vision / Vignette / Dizzy post-processing
        self._fbo_color = self.ctx.texture((width, height), 4, dtype="f2")
        self._fbo_color.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self._fbo_depth = self.ctx.depth_renderbuffer((width, height))
        self._fbo = self.ctx.framebuffer([self._fbo_color], self._fbo_depth)

        # Multisampled twin of the scene buffer, resolved into it before post-processing
        samples = min(4, self.ctx.max_samples)
        self._fbo_msaa = self.ctx.framebuffer(
            [self.ctx.renderbuffer((width, height), 4, samples=samples, dtype="f2")],
            self.ctx.depth_renderbuffer((width, height), samples=samples),
        )
        self._bloom = BloomChain(self.ctx, width, height)

        # Half-resolution mirrored view of the scene for the wet ground
        self._reflection_tex = self.ctx.texture((width // 2, height // 2), 4, dtype="f2")
        self._reflection_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self._reflection_tex.repeat_x = False
        self._reflection_tex.repeat_y = False
        self._reflection_fbo = self.ctx.framebuffer(
            [self._reflection_tex], self.ctx.depth_renderbuffer((width // 2, height // 2))
        )
        self._reflection_pass = False
        # See-through draws wait until everything solid is on screen.
        self._translucent: list[Callable[[], None]] = []

        quad = np.asarray(
            [-1, -1, 0, 0, 1, -1, 1, 0, 1, 1, 1, 1, -1, -1, 0, 0, 1, 1, 1, 1, -1, 1, 0, 1],
            dtype=np.float32,
        )
        q_vbo = self.ctx.buffer(quad.tobytes())
        self._post_vao = self.ctx.vertex_array(self._post_prog, [(q_vbo, "2f 2f", "in_pos", "in_uv")])
        self._hud_vao = self.ctx.vertex_array(self._hud_prog, [(q_vbo, "2f 2f", "in_pos", "in_uv")])
        self._sky_vao = self.ctx.vertex_array(
            self._sky_prog, [(q_vbo, "2f 8x", "in_pos")]
        )

        # Base geometry VAOs
        self._unit_box = self._upload_raw_verts(_make_box_vertices(1.0, 1.0, 1.0))
        self._shapes = {
            name: self._upload_raw_verts(lathe_vertices(profile)) for name, profile in SHAPES.items()
        }
        self._ground_plane = self._upload_raw_verts(_make_plane_vertices(240.0, 240.0))

        self._town = [
            (material, self._upload_raw_verts(verts)) for material, verts in build_town()
        ]

        self._clue_props = {
            key: [(material, self._upload_raw_verts(verts)) for material, verts in batches]
            for key, batches in build_clue_props().items()
        }

        # GPU particle buffer (220 floating night embers / sunrise motes)
        rng = np.random.default_rng(42)
        p_data = np.column_stack(
            [
                rng.uniform(-9.0, 9.0, 220),
                rng.uniform(0.2, 2.0, 220),
                rng.uniform(-25.0, 23.0, 220),
                rng.uniform(0.0, 1.0, 220),
            ]
        ).astype(np.float32)
        p_vbo = self.ctx.buffer(p_data.tobytes())
        self._particle_vao = self.ctx.vertex_array(
            self._particle_prog, [(p_vbo, "3f 1f", "in_pos", "in_phase")]
        )

        # Textures
        self._tex_street = self._load_texture(IMG_DIR / "street_cobble.jpg")
        self._tex_wall = self._load_texture(IMG_DIR / "wall_stucco.jpg")
        self._tex_wood = self._load_texture(IMG_DIR / "stall_wood.jpg")

        # Real CC0 .glb 3D models (night-market architecture, props, characters & Tiger!)
        self._mesh_tiger = self._load_glb_model(
            GLB_DIR
            / "threedassets-exotic-wildlife-hd-bengal-tiger-prowling-b1de9790"
            / "exotic-wildlife-hd-bengal-tiger-prowling-b1de9790.glb",
            target_height=1.55,
            rotate_y_deg=0.0,
        )
        self._mesh_stall = self._load_glb_model(
            GLB_DIR / "grab3d-fish-market-stall" / "fish-market-stall-light.glb",
            target_height=3.6,
            detail_cell=0.025,
        )
        self._mesh_pagoda = self._load_glb_model(
            GLB_DIR / "polyfork-chinese-octagonal-pagoda-e8d7aa" / "chinese-octagonal-pagoda-e8d7aa.glb",
            target_height=16.5,
        )
        self._mesh_red_lantern = self._load_glb_model(
            GLB_DIR / "grab3d-paper-lantern-red" / "paper-lantern-red.glb",
            target_height=0.85,
            detail_cell=0.045,
        )
        self._mesh_cart = self._load_glb_model(
            GLB_DIR / "grab3d-market-cart" / "market-cart.glb",
            target_height=2.1,
            detail_cell=0.02,
        )
        self._mesh_lion = self._load_glb_model(
            GLB_DIR / "polyfork-guardian-lion-statue-5bde18" / "guardian-lion-statue-5bde18.glb",
            target_height=1.6,
        )
        self._mesh_barrel = self._load_glb_model(
            GLB_DIR
            / "blenderkit-083b1b60-53a9-4991-9263-24113d71f6ed"
            / "stylized-medieval-wooden-barrel_gltf.glb",
            target_height=0.95,
            detail_cell=0.03,
        )
        self._mesh_lantern = self._load_glb_model(
            GLB_DIR
            / "threedassets-lantern-watch-hanging-wall-lantern"
            / "lantern-watch-hanging-wall-lantern.glb",
            target_height=1.25,
        )
        self._mesh_villager = self._load_glb_model(
            GLB_DIR / "grab3d-medieval-villager" / "medieval-villager-light.glb",
            target_height=1.85,
            detail_cell=0.010,
        )
        # Coarser copies for the crowd: they are many and rarely seen up close.
        self._mesh_crowd_villager = self._load_glb_model(
            GLB_DIR / "grab3d-medieval-villager" / "medieval-villager-light.glb",
            target_height=1.74,
            detail_cell=0.034,
        )
        self._mesh_crowd_judge = self._load_glb_model(
            GLB_DIR / "grab3d-judge" / "judge-light.glb",
            target_height=1.80,
            detail_cell=0.034,
        )
        self._mesh_judge = self._load_glb_model(
            GLB_DIR / "grab3d-judge" / "judge-light.glb",
            target_height=1.92,
            detail_cell=0.010,
        )

        # Typography & illustrated UI assets
        self._font_xs = pygame.font.SysFont("segoeui,arial", 18, bold=True)
        self._font_sm = pygame.font.SysFont("segoeui,arial", 20, bold=True)
        self._font_md = pygame.font.SysFont("georgia,serif", 22, bold=True)
        self._font_lg = pygame.font.SysFont("georgia,serif", 38, bold=True)
        self._font_pinyin = pygame.font.SysFont("segoeui,dejavusans,arial", 23, bold=True)
        self._hud_surface = pygame.Surface((width, height), pygame.SRCALPHA)
        self._hud_tex = self.ctx.texture((width, height), 4)
        self._hud_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)

        self._title_art = self._load_ui_image(IMG_DIR / "title_bg.png", (width, height))
        self._illusions: dict[str, tuple[Illusion, tuple[list[_Mesh], list[_Mesh]]]] = {}
        self._portraits: dict[str, pygame.Surface | None] = {
            "friend": self._load_ui_image(PORTRAIT_DIR / "portrait_friend.png", (170, 170)),
            "prejudice": self._load_ui_image(PORTRAIT_DIR / "witness_prejudice.png", (170, 170)),
            "gossip": self._load_ui_image(PORTRAIT_DIR / "witness_gossip.png", (170, 170)),
            "condemnation": self._load_ui_image(
                PORTRAIT_DIR / "witness_condemnation.png", (170, 170)
            ),
        }

    def toggle_debug(self) -> bool:
        self.debug_mode = not self.debug_mode
        return self.debug_mode

    def _upload_raw_verts(self, verts: np.ndarray) -> _Mesh:
        vbo = self.ctx.buffer(np.ascontiguousarray(verts, dtype=np.float32).tobytes())
        return _Mesh(
            lit=self.ctx.vertex_array(
                self._scene_prog, [(vbo, "3f 3f 2f", "in_pos", "in_norm", "in_uv")]
            ),
            shadow=self.ctx.vertex_array(self._shadow_prog, [(vbo, "3f 20x", "in_pos")]),
        )

    def _emit(self, mesh: _Mesh, model: glm.mat4) -> None:
        """Draw into whichever pass is active."""
        if self._shadow_pass:
            self._shadow_prog["u_model"].write(_mat4_bytes(model))
            mesh.shadow.render(moderngl.TRIANGLES)
        else:
            self._scene_prog["u_model"].write(_mat4_bytes(model))
            mesh.lit.render(moderngl.TRIANGLES)

    def _set_rig(
        self,
        *,
        enabled: bool,
        height: float = 1.0,
        walk: float = 0.0,
        phase: float = 0.0,
        gesture: float = 0.0,
        time: float = 0.0,
        quadruped: bool = False,
    ) -> None:
        for prog in (self._scene_prog, self._shadow_prog):
            values = {
                "u_rig": (2 if quadruped else 1) if enabled else 0,
                "u_height": height,
                "u_walk": walk,
                "u_phase": phase,
                "u_gesture": gesture,
                "u_anim_time": time,
            }
            for name, value in values.items():
                # The GLSL compiler drops uniforms a program does not use.
                if name in prog:
                    prog[name].value = value

    def _configure_texture(self, tex: moderngl.Texture, *, repeat: bool = True) -> None:
        tex.build_mipmaps()
        tex.repeat_x = repeat
        tex.repeat_y = repeat
        tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        max_aniso = float(getattr(self.ctx, "max_anisotropy", 1.0))
        if max_aniso > 1.0:
            tex.anisotropy = min(8.0, max_aniso)

    def _load_texture(self, path: Path) -> moderngl.Texture | None:
        if not path.exists():
            return None
        try:
            img = Image.open(path).convert("RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            tex = self.ctx.texture(img.size, 4, img.tobytes())
            self._configure_texture(tex, repeat=True)
            return tex
        except OSError:
            return None

    def _load_glb_model(
        self,
        path: Path,
        *,
        target_height: float,
        rotate_y_deg: float = 0.0,
        detail_cell: float | None = None,
    ) -> list[_GpuPart]:
        if not path.exists():
            return []
        try:
            parts = load_glb_parts(
                path,
                target_height=target_height,
                rotate_y_deg=rotate_y_deg,
                detail_cell=detail_cell,
            )
            gpu_parts: list[_GpuPart] = []
            for p in parts:
                vao = self._upload_raw_verts(p.vertices)
                tex: moderngl.Texture | None = None
                if p.texture_rgba is not None and p.texture_size is not None:
                    tex = self.ctx.texture(p.texture_size, 4, p.texture_rgba)
                    self._configure_texture(tex, repeat=True)
                gpu_parts.append(_GpuPart(vao=vao, texture=tex, base_color=p.base_color))
            return gpu_parts
        except (OSError, ValueError, KeyError, RuntimeError):
            return []

    @staticmethod
    def _load_ui_image(path: Path, size: tuple[int, int]) -> pygame.Surface | None:
        if not path.exists():
            return None
        try:
            surf = pygame.image.load(str(path)).convert_alpha()
            return pygame.transform.smoothscale(surf, size)
        except pygame.error:
            return None

    def _sync_cursor(self, started: bool, outcome: str) -> None:
        if self._hidden:
            return
        ended = outcome in ("victory_full", "victory_bitter", "defeat_caught", "defeat_timeout")
        should_grab = started and not ended
        if should_grab != self._cursor_grabbed:
            pygame.event.set_grab(should_grab)
            pygame.mouse.set_visible(not should_grab)
            self._cursor_grabbed = should_grab

    def _draw_mesh_parts(
        self,
        parts: list[_GpuPart],
        model: glm.mat4,
        *,
        tint: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
        emissive: float = 0.0,
        rim_color: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rim_power: float = 0.0,
    ) -> None:
        self._scene_prog["u_emissive"].value = emissive
        self._scene_prog["u_rim_color"].value = rim_color
        self._scene_prog["u_rim_power"].value = rim_power
        self._scene_prog["u_uv_scale"].value = 1.0
        for part in parts:
            col = (
                part.base_color[0] * tint[0],
                part.base_color[1] * tint[1],
                part.base_color[2] * tint[2],
                part.base_color[3] * tint[3],
            )
            self._scene_prog["u_base_color"].value = col
            if part.texture is not None:
                part.texture.use(0)
                self._scene_prog["u_has_tex"].value = 1
            else:
                self._scene_prog["u_has_tex"].value = 0
            self._emit(part.vao, model)

    def _flush_translucent(self, target: moderngl.Framebuffer) -> None:
        """Blend the queued draws over the solid scene without writing depth."""
        queue, self._translucent = self._translucent, []
        for draw in queue:
            # Depth first, colour second: a body never shows its own inner triangles.
            target.color_mask = (False, False, False, False)
            draw()
            target.color_mask = (True, True, True, True)
            target.depth_mask = False
            self.ctx.depth_func = "<="
            draw()
            self.ctx.depth_func = "<"
            target.depth_mask = True

    def _draw_box(
        self,
        cx: float,
        cy: float,
        cz: float,
        sx: float,
        sy: float,
        sz: float,
        color: tuple[float, float, float, float],
        *,
        tex: moderngl.Texture | None = None,
        uv_scale: float = 1.0,
        emissive: float = 0.0,
        rim_color: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rim_power: float = 0.0,
    ) -> None:
        m = glm.translate(glm.mat4(1.0), glm.vec3(cx, cy, cz))
        m = glm.scale(m, glm.vec3(sx, sy, sz))
        self._draw_box_matrix(
            m, color, tex=tex, uv_scale=uv_scale, emissive=emissive,
            rim_color=rim_color, rim_power=rim_power,
        )

    def _draw_box_matrix(
        self,
        m: glm.mat4,
        color: tuple[float, float, float, float],
        *,
        tex: moderngl.Texture | None = None,
        uv_scale: float = 1.0,
        emissive: float = 0.0,
        rim_color: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rim_power: float = 0.0,
    ) -> None:
        # Glowing markers are light sources, not occluders.
        if self._shadow_pass and emissive > 1.0:
            return
        self._scene_prog["u_base_color"].value = color
        self._scene_prog["u_emissive"].value = emissive
        self._scene_prog["u_rim_color"].value = rim_color
        self._scene_prog["u_rim_power"].value = rim_power
        self._scene_prog["u_uv_scale"].value = uv_scale
        if tex is not None:
            tex.use(0)
            self._scene_prog["u_has_tex"].value = 1
        else:
            self._scene_prog["u_has_tex"].value = 0
        self._emit(self._unit_box, m)

    def _draw_illusions(
        self,
        sector_states: dict[str, str],
        player_pos: tuple[float, float, float],
        ticks_s: float,
    ) -> None:
        """The pieces over the examined proof nearest to the player."""
        open_proofs = [
            v for v in self._hud.viewpoints if sector_states.get(v.sector_id) == "clue_found"
        ]
        if not open_proofs:
            return
        reveal, hunt = self._hud.reveal, self._hud.hunt
        wanted = reveal[0] if reveal else hunt.sector_id if hunt else None
        # One picture at a time: two would overlap down the street, and cost frames.
        proof = next(
            (v for v in open_proofs if v.sector_id == wanted),
            min(
                open_proofs,
                key=lambda v: math.hypot(v.spot[0] - player_pos[0], v.spot[1] - player_pos[2]),
            ),
        )
        morph = 0.0
        if reveal and reveal[0] == proof.sector_id:
            apart, morph = 0.0, reveal[1]
        elif proof.sector_id in self._hud.solved:
            apart, morph = scatter((player_pos[0], player_pos[2]), proof.spot), 1.0
        else:
            match = hunt.match if hunt and hunt.sector_id == proof.sector_id else 0.0
            # Never quite whole until it locks.
            apart = 0.0 if match >= 1.0 else max(0.12, 1.0 - match)
        if hunt and hunt.hint and hunt.sector_id == proof.sector_id:
            self._draw_footprints(proof, 1.2 + 0.5 * math.sin(ticks_s * 4.0))
        if self._shadow_pass:
            return
        if proof.sector_id not in self._illusions:
            built = build_illusion(proof.sector_id, proof.spot, proof.target, proof.clue)
            forward = viewing_basis(proof.spot, proof.target)[2]
            self._illusions[proof.sector_id] = (
                built,
                tuple([self._shard_mesh(s, forward) for s in half] for half in (built.tiger, built.truth)),
            )
        built, meshes = self._illusions[proof.sector_id]
        for is_truth, index, centre, size in transition(built, morph):
            shard = (built.truth if is_truth else built.tiger)[index]
            self._draw_shard(shard, meshes[is_truth][index], centre, size, apart, ticks_s, player_pos)

    def _shard_mesh(self, shard: Shard, forward: tuple[float, float, float]) -> _Mesh:
        normal = (-forward[0], -forward[1], -forward[2])
        return self._upload_raw_verts(
            np.asarray([(*corner, *normal, 0.0, 0.0) for corner in shard.corners], dtype=np.float32)
        )

    def _draw_marker(self, player_pos: tuple[float, float, float], ticks_s: float) -> None:
        """A spinning diamond over the witness who is waiting for the player."""
        if self._hud.marker is None or self._shadow_pass:
            return
        x, z, ready = self._hud.marker
        if self._diamond is None:
            self._diamond = self._upload_raw_verts(diamond_vertices())
        bob = 0.07 * math.sin(ticks_s * 3.0)
        m = glm.translate(glm.mat4(1.0), glm.vec3(x, HEIGHT + bob, z))
        m = glm.rotate(m, ticks_s * 1.8, glm.vec3(0, 1, 0))
        m = glm.scale(m, glm.vec3(marker_scale(math.hypot(x - player_pos[0], z - player_pos[2]))))
        self._scene_prog["u_has_tex"].value = 0
        self._scene_prog["u_rim_power"].value = 0.0
        self._scene_prog["u_base_color"].value = (*(READY_RGB if ready else LISTEN_RGB), 1.0)
        self._scene_prog["u_emissive"].value = 0.85 + 0.25 * math.sin(ticks_s * 3.0)
        self._emit(self._diamond, m)

    def _draw_trail(self, player_pos: tuple[float, float, float], ticks_s: float) -> None:
        """Soft gold chevrons on the cobbles, only while the player needs them."""
        if self._hud.trail is None or self._shadow_pass or self._reflection_pass:
            return
        x, z, strength = self._hud.trail
        for cx, cz, heading, light in trail_chevrons((player_pos[0], player_pos[2]), (x, z), ticks_s):
            base = glm.rotate(
                glm.translate(glm.mat4(1.0), glm.vec3(cx, 0.025, cz)), heading, glm.vec3(0, 1, 0)
            )
            # Two strokes that meet at the tip, which is ahead (local +z).
            for side in (-1.0, 1.0):
                m = glm.translate(base, glm.vec3(side * 0.13, 0.0, 0.0))
                m = glm.rotate(m, -side * glm.radians(48.0), glm.vec3(0, 1, 0))
                m = glm.scale(m, glm.vec3(0.07, 0.012, 0.40))
                self._draw_box_matrix(
                    m, (1.0, 0.80, 0.36, 0.75 * strength * light), emissive=0.75
                )

    def _draw_footprints(self, proof: ViewpointView, glow: float) -> None:
        """Where to stand, pointing at what to look at."""
        x, z = proof.spot
        heading = math.atan2(proof.target[0] - x, proof.target[2] - z)
        base = glm.rotate(
            glm.translate(glm.mat4(1.0), glm.vec3(x, 0.03, z)), heading, glm.vec3(0, 1, 0)
        )
        for side in (-0.22, 0.22):
            for dx, dz, sx, sz in ((0.0, -0.05, 0.22, 0.40), (-0.07, 0.24, 0.08, 0.09), (0.07, 0.24, 0.08, 0.09)):
                m = glm.translate(base, glm.vec3(side + dx, 0.0, dz))
                m = glm.scale(m, glm.vec3(sx, 0.02, sz))
                self._draw_box_matrix(m, (0.25, 0.95, 0.90, 1.0), emissive=glow)

    def _draw_shard(
        self,
        shard: Shard,
        mesh: _Mesh,
        centre: tuple[float, float, float],
        size: float,
        apart: float,
        ticks_s: float,
        eye: tuple[float, float, float],
    ) -> None:
        """Flat and bright from the right angle; tumbling and dim from anywhere else."""
        # A shard next to the camera would fill the screen: it shrinks out of the way.
        room = max(0.0, min(1.0, (math.dist(eye, centre) - 0.8) / 1.2))
        size *= room * (1.0 - 0.35 * apart)
        if size <= 0.02:
            return
        m = glm.translate(glm.mat4(1.0), glm.vec3(*centre))
        if apart > 0.0:
            for angle, axis in zip(shard.tumble, ((1, 0, 0), (0, 1, 0), (0, 0, 1)), strict=True):
                wobble = angle * (1.3 + 0.25 * math.sin(ticks_s * 1.3 + angle * 7.0))
                m = glm.rotate(m, wobble * apart, glm.vec3(*axis))
        m = glm.scale(m, glm.vec3(size))
        self._scene_prog["u_has_tex"].value = 0
        self._scene_prog["u_rim_power"].value = 0.0
        self._scene_prog["u_base_color"].value = (*shard.colour, 1.0)
        self._scene_prog["u_emissive"].value = shard.glow * (1.0 - 0.55 * apart)
        self._emit(mesh, m)

    def _draw_rain(
        self, proj: glm.mat4, view: glm.mat4, eye: tuple[float, float, float], ticks_s: float
    ) -> None:
        prog = self._rain_prog
        prog["u_proj"].write(_mat4_bytes(proj))
        prog["u_view"].write(_mat4_bytes(view))
        prog["u_cam"].value = eye
        prog["u_box"].value = BOX
        prog["u_streak"].value = STREAK
        prog["u_time"].value = ticks_s
        self._rain_vao.render(moderngl.LINES)

    def _sign_texture(self, text: str) -> moderngl.Texture:
        if text not in self._sign_textures:
            surface = paint_sign(text, self._font_lg)
            tex = self.ctx.texture(surface.get_size(), 4, pygame.image.tobytes(surface, "RGBA", True))
            self._configure_texture(tex, repeat=False)
            self._sign_textures[text] = tex
        return self._sign_textures[text]

    def _draw_sign(self, sign: Sign) -> None:
        """A post, a wooden back and the painted name on both faces."""
        top = sign.bottom + BOARD_HEIGHT
        centre = sign.bottom + BOARD_HEIGHT * 0.5
        wood = (0.28, 0.17, 0.10, 1.0)
        self._draw_box(sign.post_x, (top + 0.2) * 0.5, sign.z, 0.16, top + 0.2, 0.16, wood)
        self._draw_box((sign.x + sign.post_x) * 0.5, top + 0.1, sign.z, abs(sign.post_x - sign.x) * 2, 0.1, 0.1, wood)
        self._draw_box(sign.x, centre, sign.z, BOARD_WIDTH + 0.12, BOARD_HEIGHT + 0.12, 0.08, wood)
        if self._sign_quad is None:
            w, h = BOARD_WIDTH * 0.5, BOARD_HEIGHT * 0.5
            corners = ((-w, -h, 0, 0), (w, -h, 1, 0), (w, h, 1, 1), (-w, -h, 0, 0), (w, h, 1, 1), (-w, h, 0, 1))
            self._sign_quad = self._upload_raw_verts(
                np.asarray([(x, y, 0.0, 0.0, 0.0, 1.0, u, v) for x, y, u, v in corners], dtype=np.float32)
            )
        self._scene_prog["u_base_color"].value = (1.0, 1.0, 1.0, 1.0)
        self._scene_prog["u_emissive"].value = 0.35
        self._scene_prog["u_rim_power"].value = 0.0
        self._scene_prog["u_uv_scale"].value = 1.0
        self._sign_texture(sign.text).use(0)
        self._scene_prog["u_has_tex"].value = 1
        for turn in (0.0, math.pi):
            m = glm.translate(glm.mat4(1.0), glm.vec3(sign.x, centre, sign.z))
            m = glm.rotate(m, turn, glm.vec3(0, 1, 0))
            self._emit(self._sign_quad, glm.translate(m, glm.vec3(0.0, 0.0, 0.05)))

    def _draw_exit_gate(self, gate_pos: tuple[float, float, float], swing: float) -> None:
        """Green frame that marks the exit, and the two wooden doors behind it."""
        gx, _, gz = gate_pos
        green = (0.18, 0.92, 0.58, 1.0)
        glow = 0.35 + 0.55 * swing
        for side in (-1.0, 1.0):
            self._draw_box(gx + side * 2.25, 2.3, gz, 0.22, 4.6, 0.22, green, emissive=glow)
        self._draw_box(gx, 4.65, gz, 4.9, 0.22, 0.3, green, emissive=glow + 0.2)

        wood = (0.42, 0.20, 0.12, 1.0)
        gold = (0.95, 0.70, 0.25, 1.0)
        for side in (-1.0, 1.0):
            hinge = glm.translate(glm.mat4(1.0), glm.vec3(side * DOOR_WIDTH, 0.0, GATE_Z))
            turn = glm.rotate(hinge, glm.radians(side * DOOR_OPEN_DEG * swing), glm.vec3(0, 1, 0))
            centre = glm.translate(turn, glm.vec3(-side * DOOR_WIDTH / 2, DOOR_HEIGHT / 2, 0.0))
            panel = glm.scale(centre, glm.vec3(DOOR_WIDTH - 0.04, DOOR_HEIGHT, 0.18))
            self._draw_box_matrix(panel, wood, emissive=0.12)
            # Rows of studs, like the gates of old city walls.
            for row in (-1.4, -0.45, 0.5, 1.45):
                for column in (-0.65, 0.0, 0.65):
                    stud = glm.translate(centre, glm.vec3(column, row, -0.12))
                    self._draw_box_matrix(
                        glm.scale(stud, glm.vec3(0.16, 0.16, 0.08)), gold, emissive=0.4
                    )

    def render(
        self,
        *,
        started: bool,
        fear_vision: bool,
        player_pos: tuple[float, float, float],
        yaw_deg: float,
        pitch_deg: float,
        roll_deg: float,
        belief_voices: int,
        remaining_sec: float,
        climax_remaining_sec: float,
        debunked_count: int,
        total_sectors: int,
        outcome: str,
        sector_states: dict[str, str],
        layouts: list[
            tuple[
                str,
                tuple[float, float, float],
                tuple[float, float, float],
                tuple[float, float, float],
                tuple[float, float, float],
            ]
        ],
        walls: list[tuple[float, float, float, float, float]],
        friend_pos: tuple[float, float, float],
        gate_pos: tuple[float, float, float],
        tiger_stage: int,
        tiger_pos: tuple[float, float, float],
        prompt_lines: list[str],
        active_dialogue_sector: str | None = None,
        has_nearby_target: bool = False,
        townsfolk: Sequence[TownspersonView] = (),
        paused: bool = False,
        hud: HudView | None = None,
    ) -> None:
        self._hud = hud or HudView()
        self._paused = paused
        self._sync_cursor(started and not paused, outcome)
        ticks_s = pygame.time.get_ticks() * 0.001

        # Smooth cinematic FOV zoom when interrogating a witness
        target_fov = 54.0 if active_dialogue_sector is not None else 70.0
        self._fov += (target_fov - self._fov) * 0.14

        # Atmosphere colors
        if outcome in ("victory_full", "victory_bitter"):
            fog_col = (0.42, 0.30, 0.22)
            fog_dens = 0.016
            amb_sky, amb_gnd = (0.65, 0.52, 0.40), (0.28, 0.22, 0.18)
            sun_col = (1.0, 0.82, 0.55)
            zenith, moon_col, stars = (0.28, 0.38, 0.62), (1.0, 0.86, 0.55), 0.0
        elif fear_vision:
            fog_col = (0.05, 0.04, 0.16)
            fog_dens = 0.028
            amb_sky, amb_gnd = (0.20, 0.18, 0.42), (0.08, 0.06, 0.16)
            sun_col = (0.35, 0.45, 0.85)
            zenith, moon_col, stars = (0.02, 0.01, 0.09), (0.55, 0.75, 1.0), 1.4
        elif belief_voices == 2:
            fog_col = (0.18, 0.04, 0.06)
            fog_dens = 0.045
            amb_sky, amb_gnd = (0.30, 0.12, 0.15), (0.12, 0.05, 0.06)
            sun_col = (0.55, 0.28, 0.30)
            zenith, moon_col, stars = (0.05, 0.01, 0.04), (1.0, 0.45, 0.35), 0.45
        elif belief_voices >= 3:
            fog_col = (0.11, 0.01, 0.02)
            fog_dens = 0.062
            amb_sky, amb_gnd = (0.22, 0.05, 0.06), (0.08, 0.02, 0.02)
            sun_col = (0.65, 0.18, 0.15)
            zenith, moon_col, stars = (0.02, 0.0, 0.01), (1.0, 0.18, 0.12), 0.15
        else:
            fog_col = (0.09, 0.12, 0.24)
            fog_dens = 0.017
            amb_sky, amb_gnd = (0.30, 0.36, 0.55), (0.14, 0.13, 0.17)
            sun_col = (0.55, 0.64, 0.90)
            zenith, moon_col, stars = (0.012, 0.018, 0.065), (0.95, 0.95, 0.88), 1.0

        since = self._ending_since
        shot = ending_shot(outcome, self._hud.escaped, 0.0 if since is None else ticks_s - since)
        swing = door_swing(outcome, self._hud.gate_opens_in)
        if shot is not None:
            # The match is over: from here on the camera tells how it ended.
            player_pos = shot.camera
            yaw_deg, pitch_deg, roll_deg = shot.yaw_deg, shot.pitch_deg, shot.roll_deg
            fear_vision = False
            if shot.tiger is not None:
                tiger_stage, tiger_pos = 3, shot.tiger
                self._hud = replace(self._hud, pouncing=shot.roaring)
            else:
                tiger_stage, swing = 0, 1.0

        # Camera matrices (matches WorldState yaw/pitch/roll)
        proj = glm.perspective(glm.radians(self._fov), self.width / self.height, 0.1, 220.0)
        view = glm.mat4(1.0)
        view = glm.rotate(view, glm.radians(roll_deg), glm.vec3(0, 0, 1))
        view = glm.rotate(view, glm.radians(-pitch_deg), glm.vec3(1, 0, 0))
        view = glm.rotate(view, glm.radians(180.0 - yaw_deg), glm.vec3(0, 1, 0))
        view = glm.translate(view, glm.vec3(-player_pos[0], -player_pos[1], -player_pos[2]))

        settings = self.settings
        self.ctx.enable(moderngl.DEPTH_TEST)
        self._scene_prog["u_shadows_on"].value = int(settings.shadows)
        self._scene_prog["u_lights_on"].value = int(settings.lights)
        self._scene_prog["u_fog_on"].value = int(settings.fog)
        self._scene_prog["u_wet"].value = 0
        self._scene_prog["u_reflection"].value = 2
        self._scene_prog["u_screen"].value = (float(self.width), float(self.height))
        self._scene_prog["u_proj"].write(_mat4_bytes(proj))
        self._scene_prog["u_view"].write(_mat4_bytes(view))
        self._scene_prog["u_cam_pos"].value = player_pos
        self._scene_prog["u_fog_color"].value = fog_col
        self._scene_prog["u_fog_density"].value = fog_dens
        self._scene_prog["u_ambient_sky"].value = amb_sky
        self._scene_prog["u_ambient_ground"].value = amb_gnd
        self._scene_prog["u_sun_dir"].value = MOON_LIGHT_DIR
        self._scene_prog["u_sun_col"].value = sun_col

        light_positions: list[tuple[float, float, float]] = []
        light_colors: list[tuple[float, float, float]] = []
        for sector_id, lantern, _, _, _ in layouts[:3]:
            st = sector_states.get(sector_id, "pending")
            light_positions.append((lantern[0], 4.2, lantern[2]))
            light_colors.append(STATE_COLORS.get(st, (1.0, 0.75, 0.3)))
        while len(light_positions) < 3:
            light_positions.append((0.0, 5.0, 0.0))
            light_colors.append((0.0, 0.0, 0.0))
        self._scene_prog["u_light_pos"].value = light_positions
        self._scene_prog["u_light_col"].value = light_colors

        screen_markers: list[tuple[float, float, str, tuple[int, int, int]]] = []
        # Nobody may stand between the player and the tiger.
        tiger_is_real = tiger_stage >= 3
        bystanders = [
            person
            for person in townsfolk
            if not tiger_is_real or math.hypot(person.x - tiger_pos[0], person.z - tiger_pos[2]) > 6.0
        ]
        if shot is not None:
            # Nor in front of the last scene.
            bystanders = [
                p for p in bystanders if math.hypot(p.x - player_pos[0], p.z - player_pos[2]) > 12.0
            ]

        def draw_world() -> None:
            screen_markers.clear()
            # Cobblestone ground
            gm = glm.translate(glm.mat4(1.0), glm.vec3(0.0, -0.01, -1.0))
            self._scene_prog["u_base_color"].value = (0.76, 0.74, 0.78, 1.0)
            self._scene_prog["u_emissive"].value = 0.0
            self._scene_prog["u_rim_power"].value = 0.0
            self._scene_prog["u_uv_scale"].value = 56.0
            if self._tex_street is not None:
                self._tex_street.use(0)
                self._scene_prog["u_has_tex"].value = 1
            else:
                self._scene_prog["u_has_tex"].value = 0
            if not self._shadow_pass and not self._reflection_pass:
                self._scene_prog["u_wet"].value = int(settings.reflections)
                self._emit(self._ground_plane, gm)
                self._scene_prog["u_wet"].value = 0

            self._draw_town()

            # Towering Chinese Octagonal Pagoda at the far end of the Plaza
            if self._mesh_pagoda:
                pm = glm.translate(glm.mat4(1.0), glm.vec3(0.0, 0.0, -32.0))
                self._draw_mesh_parts(
                    self._mesh_pagoda,
                    pm,
                    tint=(0.88, 0.76, 0.68, 1.0),
                    emissive=0.08,
                    rim_color=(0.95, 0.55, 0.25),
                    rim_power=3.0,
                )

            # Once the player explains the shadow, the wall is just a wall.
            # The shadow holds still while it is a puzzle, so the pieces fit it.
            shadow_state = sector_states.get("condemnation")
            self._draw_claw_wall(
                0.0 if shadow_state == "clue_found" else ticks_s, shadow=shadow_state != "debunked"
            )

            # Guardian lions at the entrance
            if self._mesh_lion:
                for lx, lrot in ((-3.5, 25.0), (3.5, -25.0)):
                    lm = glm.translate(glm.mat4(1.0), glm.vec3(lx, 0.0, 16.0))
                    lm = glm.rotate(lm, glm.radians(lrot), glm.vec3(0, 1, 0))
                    self._draw_mesh_parts(self._mesh_lion, lm, tint=(0.78, 0.74, 0.68, 1.0))

            self._draw_lantern_garlands(ticks_s)

            # Market stalls (textured .glb stalls lining both sides of the night market)
            for idx, (cx, cz, sx, sz, h) in enumerate(walls):
                if self._mesh_stall:
                    rot_y = 90.0 if cx < 0 else -90.0
                    tint = (0.95, 0.88, 0.82, 1.0) if idx % 2 == 0 else (0.84, 0.86, 0.94, 1.0)
                    sm = glm.translate(glm.mat4(1.0), glm.vec3(cx, 0.0, cz))
                    sm = glm.rotate(sm, glm.radians(rot_y), glm.vec3(0, 1, 0))
                    self._draw_mesh_parts(self._mesh_stall, sm, tint=tint)
                else:
                    self._draw_box(cx, h * 0.5, cz, sx, h, sz, (0.65, 0.55, 0.45, 1.0), tex=self._tex_wood, uv_scale=2.0)

            # Story props: Foreigner's Market Cart at Scene 1 + wooden barrels along the street
            if self._mesh_cart:
                cm = glm.translate(glm.mat4(1.0), glm.vec3(-5.0, 0.0, 7.6))
                cm = glm.rotate(cm, glm.radians(32.0), glm.vec3(0, 1, 0))
                self._draw_mesh_parts(self._mesh_cart, cm)
            if self._mesh_barrel:
                for bx, bz in BARREL_SPOTS:
                    bm = glm.translate(glm.mat4(1.0), glm.vec3(bx, 0.0, bz))
                    self._draw_mesh_parts(self._mesh_barrel, bm)

            self._draw_exit_gate(gate_pos, swing)

            witnesses = [(layout[0], (layout[4][0], layout[4][2])) for layout in layouts]
            for sign in place_signs(witnesses, SECTOR_LABELS_ES):
                self._draw_sign(sign)

            # Friend character (real textured .glb!)
            if shot is not None and shot.walker is not None:
                wx, wz = shot.walker
                self._draw_character(
                    wx,
                    wz,
                    face_pos=(wx, 0.0, wz + 1.0),
                    mesh=self._mesh_villager,
                    height=1.85,
                    aura=AURA_RGB["friend"],
                    fear_vision=False,
                    ticks_s=ticks_s,
                    walk=shot.stride,
                    phase=ticks_s * 3.6,
                )

            if not tiger_is_real and shot is None:
                self._draw_character(
                    friend_pos[0],
                    friend_pos[2],
                    face_pos=player_pos,
                    mesh=self._mesh_villager,
                    height=1.85,
                    costume="friend",
                    aura=AURA_RGB["friend"],
                    fear_vision=fear_vision,
                    ticks_s=ticks_s,
                    gesture=1.0 if outcome == "awakening" else 0.0,
                )

            self._draw_townsfolk(
                bystanders, player_pos, proj, view, fear_vision, ticks_s, screen_markers
            )

            # 3 Scenes: Lanterns, Clues/Decoys (real props + Fear Vision light beams), Witnesses
            objective = next_objective(
                [layout[0] for layout in layouts], sector_states, self._hud.heard, self._hud.solved
            )
            if outcome == "in_progress":
                self._draw_illusions(sector_states, player_pos, ticks_s)
                self._draw_trail(player_pos, ticks_s)
                self._draw_marker(player_pos, ticks_s)
            active_sector_id = objective[0] if objective else None
            if outcome == "awakening":
                pt = self._project_to_screen(proj, view, (friend_pos[0], 2.35, friend_pos[2]))
                if pt is not None:
                    screen_markers.append((pt[0], pt[1], "[!] AMIGO [E]", (90, 235, 245)))

            for idx, (sector_id, lantern, clue, decoy, witness) in enumerate(layouts):
                st = sector_states.get(sector_id, "pending")
                is_active = sector_id == active_sector_id
                lcol = STATE_COLORS.get(st, (1.0, 0.8, 0.3))
                lantern_emissive = 1.55 if is_active else 0.45

                self._draw_box(lantern[0], 2.2, lantern[2], 0.22, 4.4, 0.22, (0.28, 0.22, 0.18, 1.0))
                if self._mesh_lantern:
                    lm = glm.translate(glm.mat4(1.0), glm.vec3(lantern[0], 3.7, lantern[2]))
                    self._draw_mesh_parts(self._mesh_lantern, lm, emissive=0.25)
                self._draw_box(lantern[0], 4.25, lantern[2], 0.35, 0.45, 0.35, (*lcol, 1.0), emissive=lantern_emissive)

                for obj_pos, is_real in ((clue, True), (decoy, False)):
                    self._draw_clue_prop(
                        sector_id,
                        obj_pos,
                        is_real=is_real,
                        fear_vision=fear_vision and st == "pending",
                        ticks_s=ticks_s,
                    )
                hunt = self._hud.hunt
                # No label over the picture while it is coming together.
                watching = self._hud.reveal is not None or (hunt is not None and hunt.match >= 0.6)
                if st in ("pending", "clue_found") and is_active and outcome == "in_progress" and not watching:
                    # An examined proof can be examined again; the decoy cannot.
                    usable = ((clue, True), (decoy, False)) if st == "pending" else ((clue, True),)
                    for obj_pos, is_real in usable:
                        if fear_vision or math.hypot(obj_pos[0] - player_pos[0], obj_pos[2] - player_pos[2]) < 7.0:
                            pt = self._project_to_screen(proj, view, (obj_pos[0], 1.45, obj_pos[2]))
                            if pt is not None:
                                shining = fear_vision and is_real and st == "pending"
                                lbl = "[E] PISTA BRILLANTE" if shining else "[E] EXAMINAR"
                                col = (80, 250, 235) if shining else (220, 215, 195)
                                screen_markers.append((pt[0], pt[1], lbl, col))

                if tiger_is_real:
                    continue
                w_mesh = self._mesh_judge if idx in (0, 2) else self._mesh_villager
                w_aura = (0.22, 0.92, 0.98) if st == "debunked" else AURA_RGB.get(sector_id, (1.0, 0.3, 0.3))
                self._draw_character(
                    witness[0],
                    witness[2],
                    face_pos=player_pos,
                    mesh=w_mesh,
                    height=1.92 if idx in (0, 2) else 1.85,
                    costume=sector_id,
                    aura=w_aura,
                    fear_vision=fear_vision,
                    ticks_s=ticks_s + idx * 1.7,
                    gesture=self._witness_gesture(st, is_active, witness, player_pos, ticks_s),
                    tremble=0.035 if st == "panicked" else 0.0,
                )
                near = math.hypot(witness[0] - player_pos[0], witness[2] - player_pos[2]) < 11.0
                if is_active and near and outcome == "in_progress":
                    pt = self._project_to_screen(proj, view, (witness[0], 2.4, witness[2]))
                    if pt is not None:
                        w_lbl = "[E] INTERROGAR" if st == "clue_found" else "TESTIGO"
                        w_col = (90, 245, 180) if st == "clue_found" else (255, 210, 90)
                        screen_markers.append((pt[0], pt[1], w_lbl, w_col))

            # Real 3D Bengal Tiger (3 stages of materialization!)
            if shot is None or shot.tiger is not None:
                self._draw_tiger(tiger_stage, tiger_pos, player_pos, ticks_s)

        self._render_shadow_map(player_pos, draw_world)
        self._set_blobs(
            layouts,
            None if tiger_is_real else friend_pos,
            tiger_pos if tiger_stage >= 2 else None,
            bystanders,
        )

        if settings.reflections:
            # Pass 1: the world mirrored under the floor, into its own buffer
            mirrored = glm.scale(view, glm.vec3(1.0, -1.0, 1.0))
            self._reflection_fbo.use()
            self._reflection_fbo.clear(fog_col[0], fog_col[1], fog_col[2], 1.0)
            self._draw_sky(proj, mirrored, fog_col, zenith, moon_col, stars, ticks_s)
            self._scene_prog["u_view"].write(_mat4_bytes(mirrored))
            # Lighting must be computed from the camera under the floor too.
            self._scene_prog["u_cam_pos"].value = (player_pos[0], -player_pos[1], player_pos[2])
            self._scene_prog["u_clip_floor"].value = 1
            self._reflection_pass = True
            draw_world()
            self._flush_translucent(self._reflection_fbo)
            self._reflection_pass = False
            self._scene_prog["u_clip_floor"].value = 0
            self._scene_prog["u_cam_pos"].value = player_pos
            self._scene_prog["u_view"].write(_mat4_bytes(view))

        # Pass 2: the scene itself
        target = self._fbo_msaa if settings.msaa else self._fbo
        target.use()
        target.clear(fog_col[0], fog_col[1], fog_col[2], 1.0)
        self._draw_sky(proj, view, fog_col, zenith, moon_col, stars, ticks_s)
        self._reflection_tex.use(2)
        draw_world()
        self._flush_translucent(target)

        # GPU Floating Particles (night embers / dawn golden motes)
        target.depth_mask = False
        self._particle_prog["u_proj"].write(_mat4_bytes(proj))
        self._particle_prog["u_view"].write(_mat4_bytes(view))
        self._particle_prog["u_time"].value = ticks_s
        p_col = (1.0, 0.85, 0.45) if outcome in ("victory_full", "victory_bitter") else (0.95, 0.65, 0.30)
        if fear_vision:
            p_col = (0.35, 0.92, 1.0)
        self._particle_prog["u_color"].value = p_col
        self._particle_vao.render(moderngl.POINTS)
        # It drizzles all night, and clears when the truth wins.
        if outcome not in ("victory_full", "victory_bitter"):
            self._draw_rain(proj, view, player_pos, ticks_s)
        target.depth_mask = True

        if settings.msaa:
            self.ctx.copy_framebuffer(self._fbo, self._fbo_msaa)

        # Pass 3: Fullscreen Post-Processing (Bloom + Fear Vision + Vignette + Dizzy + ACES)
        self.ctx.disable(moderngl.DEPTH_TEST)
        glow = self._bloom.render(self._fbo_color) if settings.bloom else None
        self._use_screen()
        self._fbo_color.use(0)
        if glow is not None:
            glow.use(3)
        self._post_prog["u_bloom"].value = 3
        self._post_prog["u_bloom_strength"].value = 0.55 if glow is not None else 0.0
        self._post_prog["u_tonemap"].value = int(settings.tonemap)
        self._post_prog["u_scene"].value = 0
        self._post_prog["u_time"].value = ticks_s
        self._post_prog["u_fear_vision"].value = 1.0 if fear_vision else 0.0
        self._post_prog["u_dizzy"].value = 1.0 if outcome == "awakening" else 0.0
        self._post_prog["u_panic"].value = 0.0 if belief_voices <= 1 else (0.45 if belief_voices == 2 else 1.0)
        self._post_vao.render(moderngl.TRIANGLES)

        # Pass 4: Illustrated UI & Interrogation HUD
        self._render_hud(
            started=started,
            fear_vision=fear_vision,
            player_pos=player_pos,
            yaw_deg=yaw_deg,
            belief_voices=belief_voices,
            remaining_sec=remaining_sec,
            climax_remaining_sec=climax_remaining_sec,
            debunked_count=debunked_count,
            total_sectors=total_sectors,
            outcome=outcome,
            sector_states=sector_states,
            layouts=layouts,
            friend_pos=friend_pos,
            gate_pos=gate_pos,
            tiger_stage=tiger_stage,
            tiger_pos=tiger_pos,
            prompt_lines=prompt_lines,
            active_dialogue_sector=active_dialogue_sector,
            has_nearby_target=has_nearby_target,
            screen_markers=screen_markers,
        )
        pygame.display.flip()

    def _project_to_screen(
        self, proj: glm.mat4, view: glm.mat4, world_pos: tuple[float, float, float]
    ) -> tuple[float, float] | None:
        clip = proj * view * glm.vec4(world_pos[0], world_pos[1], world_pos[2], 1.0)
        if clip.w <= 0.2:
            return None
        ndc_x = clip.x / clip.w
        ndc_y = clip.y / clip.w
        if abs(ndc_x) > 0.96 or abs(ndc_y) > 0.92:
            return None
        sx = (ndc_x * 0.5 + 0.5) * self.width
        sy = (1.0 - (ndc_y * 0.5 + 0.5)) * self.height
        return (sx, sy)

    def _render_shadow_map(
        self, player_pos: tuple[float, float, float], draw_world: Callable[[], None]
    ) -> None:
        """Depth pass from the moon, centred slightly ahead of the player."""
        light_vp = shadow_matrix(player_pos[2] - 6.0)
        self._shadow_prog["u_light_vp"].write(_mat4_bytes(light_vp))
        self._scene_prog["u_light_vp"].write(_mat4_bytes(light_vp))
        self._shadow_fbo.use()
        self._shadow_fbo.clear(depth=1.0)
        self._shadow_pass = True
        draw_world()
        self._shadow_pass = False
        self._shadow_tex.use(1)
        self._scene_prog["u_tex"].value = 0
        self._scene_prog["u_shadow_map"].value = 1

    def _set_blobs(
        self,
        layouts: list[
            tuple[
                str,
                tuple[float, float, float],
                tuple[float, float, float],
                tuple[float, float, float],
                tuple[float, float, float],
            ]
        ],
        friend_pos: tuple[float, float, float] | None,
        tiger_pos: tuple[float, float, float] | None,
        townsfolk: Sequence[TownspersonView],
    ) -> None:
        blobs = [] if friend_pos is None else [(friend_pos[0], friend_pos[2], 0.65)]
        blobs += [(person.x, person.z, 0.6) for person in townsfolk]
        for _, _, clue, decoy, witness in layouts:
            if friend_pos is not None:
                blobs.append((witness[0], witness[2], 0.65))
            blobs += [(clue[0], clue[2], 0.6), (decoy[0], decoy[2], 0.6)]
        blobs += [(x, z, 0.8) for x, z in BARREL_SPOTS]
        blobs += [(-3.5, 16.0, 1.0), (3.5, 16.0, 1.0)]
        if tiger_pos is not None:
            blobs.append((tiger_pos[0], tiger_pos[2], 2.0))
        blobs = blobs[:MAX_BLOBS]
        count = len(blobs)
        blobs += [(0.0, 0.0, 1.0)] * (MAX_BLOBS - count)
        self._scene_prog["u_blobs"].value = blobs
        self._scene_prog["u_blob_count"].value = count

    def _draw_townsfolk(
        self,
        townsfolk: Sequence[TownspersonView],
        player_pos: tuple[float, float, float],
        proj: glm.mat4,
        view: glm.mat4,
        fear_vision: bool,
        ticks_s: float,
        screen_markers: list[tuple[float, float, str, tuple[int, int, int]]],
    ) -> None:
        for idx, person in enumerate(townsfolk):
            mesh = self._mesh_crowd_judge if person.variant else self._mesh_crowd_villager
            self._draw_character(
                person.x,
                person.z,
                face_pos=player_pos,
                mesh=mesh,
                height=1.80 if person.variant else 1.74,
                tint=CROWD_TINTS[idx % len(CROWD_TINTS)],
                aura=(0.95, 0.70, 0.30),
                fear_vision=fear_vision,
                ticks_s=ticks_s + idx * 0.77,
                walk=person.walk,
                phase=person.phase,
                gesture=person.gesture,
                heading=person.heading,
            )
            near = math.hypot(person.x - player_pos[0], person.z - player_pos[2]) < 12.0
            if person.speech and near and not self._shadow_pass:
                pt = self._project_to_screen(proj, view, (person.x, 2.25, person.z))
                if pt is not None:
                    screen_markers.append((pt[0], pt[1], person.speech, (240, 232, 205)))

    def _draw_sky(
        self,
        proj: glm.mat4,
        view: glm.mat4,
        horizon: tuple[float, float, float],
        zenith: tuple[float, float, float],
        moon_col: tuple[float, float, float],
        stars: float,
        ticks_s: float,
    ) -> None:
        rotation_only = glm.mat4(glm.mat3(view))
        self._sky_prog["u_inv_view_proj"].write(_mat4_bytes(glm.inverse(proj * rotation_only)))
        self._sky_prog["u_horizon"].value = horizon
        self._sky_prog["u_zenith"].value = zenith
        self._sky_prog["u_moon_dir"].value = MOON_LIGHT_DIR
        self._sky_prog["u_moon_col"].value = moon_col
        self._sky_prog["u_stars"].value = stars
        self._sky_prog["u_time"].value = ticks_s
        self.ctx.disable(moderngl.DEPTH_TEST)
        self._sky_vao.render(moderngl.TRIANGLES)
        self.ctx.enable(moderngl.DEPTH_TEST)

    def _draw_town(self) -> None:
        """Static architecture: one draw call per material."""
        identity = glm.mat4(1.0)
        self._scene_prog["u_rim_power"].value = 0.0
        self._scene_prog["u_uv_scale"].value = 1.0
        textures = {"wall": self._tex_wall, "wood": self._tex_wood, "street": self._tex_street}
        for material, vao in self._town:
            texture = textures.get(material.texture) if material.texture else None
            if texture is not None:
                texture.use(0)
            self._scene_prog["u_has_tex"].value = 0 if texture is None else 1
            self._scene_prog["u_base_color"].value = (*material.color, 1.0)
            self._scene_prog["u_emissive"].value = material.emissive
            self._emit(vao, identity)

    def _draw_lantern_garlands(self, ticks_s: float) -> None:
        """Paper lanterns swinging from the baked ropes."""
        # Hanging lights cast no useful shadow and are expensive to draw twice.
        if not self._mesh_red_lantern or self._shadow_pass:
            return
        for row_z in GARLAND_ROWS:
            for x, y in rope_points()[2:-2:2]:
                swing = math.sin(ticks_s * 1.7 + row_z + x) * 0.09
                m = glm.translate(glm.mat4(1.0), glm.vec3(x, y, row_z))
                m = glm.rotate(m, swing, glm.vec3(0, 0, 1))
                m = glm.translate(m, glm.vec3(0.0, -0.68, 0.0))
                m = glm.scale(m, glm.vec3(0.78, 0.78, 0.78))
                self._draw_mesh_parts(self._mesh_red_lantern, m, tint=(1.0, 0.35, 0.22, 1.0), emissive=1.7)

    def _draw_clue_prop(
        self,
        sector_id: str,
        pos: tuple[float, float, float],
        *,
        is_real: bool,
        fear_vision: bool,
        ticks_s: float,
    ) -> None:
        cx, _, cz = pos
        glow = fear_vision and is_real
        # Turn each object towards the middle of the street.
        model = glm.translate(glm.mat4(1.0), glm.vec3(cx, 0.0, cz))
        model = glm.rotate(model, PROP_TURN if cx < 0 else -PROP_TURN, glm.vec3(0, 1, 0))
        model = glm.scale(model, glm.vec3(PROP_SCALE))
        textures = {"wall": self._tex_wall, "wood": self._tex_wood, "street": self._tex_street}
        self._scene_prog["u_uv_scale"].value = 1.0
        self._scene_prog["u_rim_color"].value = (0.2, 1.0, 0.95)
        self._scene_prog["u_rim_power"].value = 1.6 if glow else 0.0
        for material, mesh in self._clue_props.get((sector_id, is_real), []):
            texture = textures.get(material.texture) if material.texture else None
            if texture is not None:
                texture.use(0)
            self._scene_prog["u_has_tex"].value = 0 if texture is None else 1
            self._scene_prog["u_base_color"].value = (*material.color, 1.0)
            self._scene_prog["u_emissive"].value = material.emissive + (0.45 if glow else 0.0)
            self._emit(mesh, model)
        if glow:
            # Vertical translucent cyan Fear Vision light beacon rising from the real clue
            pulse = 0.18 + 0.10 * math.sin(ticks_s * 5.0)
            if not self._shadow_pass:
                self._translucent.append(
                    lambda: self._draw_box(
                        cx, 3.2, cz, 0.12, 2.6, 0.12, (0.2, 1.0, 0.95, pulse), emissive=1.4
                    )
                )

    @staticmethod
    def _witness_gesture(
        state: str,
        is_active: bool,
        witness: tuple[float, float, float],
        player_pos: tuple[float, float, float],
        ticks_s: float,
    ) -> float:
        """Witnesses argue with their arm while their accusation is still alive."""
        if state == "panicked":
            return 1.3
        if state == "debunked" or not is_active:
            return 0.0
        near = math.hypot(witness[0] - player_pos[0], witness[2] - player_pos[2]) < 9.0
        if not near:
            return 0.0
        return max(0.0, min(1.0, 0.65 + math.sin(ticks_s * 1.3)))

    def _draw_character(
        self,
        x: float,
        z: float,
        *,
        face_pos: tuple[float, float, float],
        mesh: list[_GpuPart],
        height: float,
        tint: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
        costume: str | None = None,
        aura: tuple[float, float, float],
        fear_vision: bool,
        ticks_s: float,
        walk: float = 0.0,
        phase: float = 0.0,
        gesture: float = 0.0,
        tremble: float = 0.0,
        heading: float | None = None,
    ) -> None:
        yaw = heading if heading is not None else math.atan2(face_pos[0] - x, face_pos[2] - z)
        rim_c = aura if fear_vision else (0.0, 0.0, 0.0)
        rim_p = 1.9 if fear_vision else 0.0
        if not mesh:
            self._draw_box(x, 0.9, z, 0.65, 1.8, 0.48, (*aura, 1.0), rim_color=rim_c, rim_power=rim_p)
            return
        bob = abs(math.cos(phase)) * 0.05 * walk
        cm = glm.translate(glm.mat4(1.0), glm.vec3(x + math.sin(ticks_s * 31.0) * tremble, bob, z))
        cm = glm.rotate(cm, yaw, glm.vec3(0, 1, 0))
        # Idle weight shift keeps standing characters from looking frozen.
        cm = glm.rotate(cm, math.sin(ticks_s * 0.9) * 0.025 * (1.0 - walk), glm.vec3(0, 0, 1))
        outfit = COSTUMES.get(costume) if costume else None
        if outfit is not None:
            cm = glm.scale(cm, glm.vec3(outfit.scale))
            self._scene_prog["u_dye"].value = outfit.dye
            self._scene_prog["u_dye_top"].value = outfit.neck
            self._scene_prog["u_dye_reach"].value = outfit.wrist
        self._set_rig(
            enabled=True, height=height, walk=walk, phase=phase, gesture=gesture, time=ticks_s
        )
        self._draw_mesh_parts(mesh, cm, tint=tint, rim_color=rim_c, rim_power=rim_p)
        self._set_rig(enabled=False)
        self._scene_prog["u_dye"].value = (1.0, 1.0, 1.0, 0.0)
        for piece in outfit.pieces if outfit else ():
            m = glm.translate(cm, glm.vec3(*piece.position))
            m = glm.rotate(m, piece.pitch, glm.vec3(1, 0, 0))
            m = glm.scale(m, glm.vec3(*piece.size))
            self._scene_prog["u_base_color"].value = piece.color
            self._scene_prog["u_has_tex"].value = 0
            self._scene_prog["u_emissive"].value = 0.0
            self._scene_prog["u_rim_color"].value = rim_c
            self._scene_prog["u_rim_power"].value = rim_p
            self._emit(self._shapes[piece.shape], m)

    def _draw_tiger_face(
        self, tiger_model: glm.mat4, *, roaring: bool, ticks_s: float, eyes_only: bool = False
    ) -> None:
        """Glaring eyes and open jaws: the stock model looks friendly without them."""

        def part(x, y, z, sx, sy, sz, color, *, roll=0.0, glow=0.0) -> None:
            m = glm.translate(tiger_model, glm.vec3(x, y, z))
            m = glm.rotate(m, roll, glm.vec3(0, 0, 1))
            m = glm.scale(m, glm.vec3(sx, sy, sz))
            self._draw_box_matrix(m, color, emissive=glow)

        for side in (-1.0, 1.0):
            # Slanted slits under heavy dark brows.
            part(side * 0.25, 1.17, 3.0, 0.19, 0.055, 0.06, (1.0, 0.04, 0.0, 1.0),
                 roll=side * 0.45, glow=2.6 if roaring else 1.7)
            part(side * 0.26, 1.25, 3.02, 0.28, 0.07, 0.08, (0.05, 0.02, 0.01, 1.0), roll=side * 0.45)
        if eyes_only:
            return
        gape = 0.24 if roaring else 0.15 + 0.02 * math.sin(ticks_s * 9.0)
        part(0.0, 0.84 - gape / 2, 3.1, 0.24, gape, 0.08, (0.16, 0.0, 0.0, 1.0))
        ivory = (0.98, 0.93, 0.80, 1.0)
        for side in (-1.0, 1.0):
            # Each fang narrows in three steps down to a point.
            y = 0.89
            for width, height in ((0.06, 0.06), (0.04, 0.05), (0.018, 0.045)):
                part(side * 0.12, y - height / 2, 3.18, width, height, 0.045, ivory, glow=0.2)
                y -= height

    def _draw_claw_wall(self, ticks_s: float, *, shadow: bool) -> None:
        """A lamp-lit plaster wall with the swaying shadow the third witness fears."""
        self._draw_box(
            0.0, WALL_HEIGHT / 2, WALL_Z, WALL_WIDTH, WALL_HEIGHT, 0.3,
            (0.62, 0.48, 0.32, 1.0), emissive=0.06,
        )
        self._draw_box(
            0.0, WALL_HEIGHT + 0.15, WALL_Z, WALL_WIDTH + 0.5, 0.3, 0.6, (0.22, 0.07, 0.06, 1.0)
        )
        for index, stroke in enumerate(claw_strokes(ticks_s) if shadow else ()):
            # Each stroke sits a hair further out, so overlaps do not flicker.
            m = glm.translate(glm.mat4(1.0), glm.vec3(stroke.x, stroke.y, WALL_Z + 0.17 + index * 0.001))
            m = glm.rotate(m, stroke.angle, glm.vec3(0, 0, 1))
            m = glm.scale(m, glm.vec3(stroke.length, stroke.width, 0.02))
            self._draw_box_matrix(m, (0.05, 0.02, 0.04, 1.0))

    def _draw_tiger(
        self,
        stage: int,
        pos: tuple[float, float, float],
        player_pos: tuple[float, float, float],
        ticks_s: float,
    ) -> None:
        tx, _, tz = pos
        yaw = math.atan2(player_pos[0] - tx, player_pos[2] - tz)
        if stage == 1:
            # Glowing amber eyes in distant fog, blinking now and then
            if ticks_s % 4.3 < 0.16:
                return
            self._draw_box(tx - 0.25, 1.35, tz, 0.16, 0.10, 0.12, (1.0, 0.85, 0.2, 1.0), emissive=1.8)
            self._draw_box(tx + 0.25, 1.35, tz, 0.16, 0.10, 0.12, (1.0, 0.85, 0.2, 1.0), emissive=1.8)
            return

        galloping = stage >= 3
        leap = abs(math.sin(ticks_s * 7.0)) * 0.28 if galloping else 0.0
        tm = glm.translate(glm.mat4(1.0), glm.vec3(tx, leap, tz))
        tm = glm.rotate(tm, yaw, glm.vec3(0, 1, 0))
        # The model is very long: shorten it and pull it back so its head, not its
        # chest, leads the position the game uses.
        tm = glm.translate(tm, glm.vec3(0.0, 0.0, -0.8))
        tm = glm.scale(tm, glm.vec3(1.0, 1.0, 0.62))
        if galloping and self._hud.pouncing:
            # Rear up before the leap.
            tm = glm.rotate(tm, -0.2, glm.vec3(1, 0, 0))
            tm = glm.scale(tm, glm.vec3(1.15, 1.15, 1.0))
        if galloping:
            # Rock the body along its spine so every bound has weight.
            tm = glm.rotate(tm, math.sin(ticks_s * 14.0) * 0.11, glm.vec3(1, 0, 0))
        else:
            breath = 1.0 + math.sin(ticks_s * 2.0) * 0.025
            tm = glm.scale(tm, glm.vec3(breath, breath, 1.0))
        if self._mesh_tiger:
            if stage == 2:
                # A shadow of a tiger: see-through, so it must not cast one itself.
                if not self._shadow_pass:
                    self._draw_tiger_face(tm, roaring=False, ticks_s=ticks_s, eyes_only=True)
                    self._translucent.append(
                        lambda: self._draw_mesh_parts(
                            self._mesh_tiger,
                            tm,
                            tint=(0.06, 0.02, 0.03, 0.62),
                            emissive=0.0,
                            rim_color=(0.75, 0.10, 0.08),
                            rim_power=3.6,
                        )
                    )
            else:
                pulse = 0.85 + 0.15 * math.sin(ticks_s * 8.0)
                self._set_rig(
                    enabled=True, quadruped=True, height=1.55, walk=1.0, phase=ticks_s * 14.0
                )
                self._draw_mesh_parts(
                    self._mesh_tiger,
                    tm,
                    tint=(0.78, 0.60, 0.48, 1.0),
                    emissive=0.02 * pulse,
                    rim_color=(0.45, 0.03, 0.01),
                    rim_power=4.8,
                )
                self._set_rig(enabled=False)
                self._draw_tiger_face(tm, roaring=self._hud.pouncing, ticks_s=ticks_s)
        else:
            self._draw_box(tx, 1.0, tz, 1.4, 1.2, 2.2, (0.9, 0.35, 0.1, 1.0), emissive=0.3)

    def _render_hud(
        self,
        *,
        started: bool,
        fear_vision: bool,
        player_pos: tuple[float, float, float],
        yaw_deg: float,
        belief_voices: int,
        remaining_sec: float,
        climax_remaining_sec: float,
        debunked_count: int,
        total_sectors: int,
        outcome: str,
        sector_states: dict[str, str],
        layouts: list[
            tuple[
                str,
                tuple[float, float, float],
                tuple[float, float, float],
                tuple[float, float, float],
                tuple[float, float, float],
            ]
        ],
        friend_pos: tuple[float, float, float],
        gate_pos: tuple[float, float, float],
        tiger_stage: int,
        tiger_pos: tuple[float, float, float],
        prompt_lines: list[str],
        active_dialogue_sector: str | None,
        has_nearby_target: bool,
        screen_markers: list[tuple[float, float, str, tuple[int, int, int]]],
    ) -> None:
        self._hud_surface.fill((0, 0, 0, 0))
        self._remaining_sec = remaining_sec
        self._debunked, self._total = debunked_count, total_sectors
        self._voices = belief_voices
        cx, cy = self.width // 2, self.height // 2

        if not started:
            self._draw_title_screen(cx, cy)
        else:
            if active_dialogue_sector is None and not self._paused and outcome not in ENDED:
                for mx, my, mlbl, mcol in screen_markers:
                    ms = self._font_xs.render(mlbl, True, mcol)
                    pad_w, pad_h = ms.get_width() + 16, ms.get_height() + 8
                    pill = pygame.Surface((pad_w, pad_h), pygame.SRCALPHA)
                    pygame.draw.rect(pill, (10, 12, 22, 200), pill.get_rect(), border_radius=8)
                    pygame.draw.rect(pill, (*mcol, 190), pill.get_rect(), 1, border_radius=8)
                    pill.blit(ms, (8, 4))
                    # Keep labels below the top bar and the objective line.
                    top = max(92, int(my - pad_h * 0.5))
                    self._hud_surface.blit(pill, (int(mx - pad_w * 0.5), top))

            # Once it is over there is nothing left to steer: just the scene and the verdict.
            ended = outcome in ENDED
            if not ended:
                self._draw_top_bar(
                    belief_voices, remaining_sec, debunked_count, total_sectors, fear_vision
                )
                self._draw_compass(outcome, player_pos, yaw_deg, sector_states, layouts, friend_pos, gate_pos)
            if self.debug_mode:
                dbg = (
                    f"DEBUG [F3] | P:({player_pos[0]:.1f},{player_pos[1]:.2f},{player_pos[2]:.1f})"
                    f" | Tigre S{tiger_stage}:({tiger_pos[0]:.1f},{tiger_pos[2]:.1f})"
                )
                self._hud_surface.blit(self._font_xs.render(dbg, True, (90, 245, 140)), (22, 62))

            # Reactive crosshair
            ring_col = (90, 245, 220, 230) if has_nearby_target else (255, 255, 255, 175)
            if not ended:
                pygame.draw.circle(self._hud_surface, ring_col, (cx, cy), 6 if has_nearby_target else 3, 2)

            panel = self._hud
            if self._paused:
                pass  # the paused clock must not be a chance to study the answers
            elif outcome == "climax_chase":
                draw_chase(self._hud_surface, self._fonts(), panel)
            elif panel.dialogue is not None and active_dialogue_sector is not None:
                aura = AURA_RGB.get(active_dialogue_sector, (1.0, 0.75, 0.3))
                draw_interrogation(
                    self._hud_surface,
                    self._fonts(),
                    panel.dialogue,
                    self._portraits.get(active_dialogue_sector),
                    (int(aura[0] * 255), int(aura[1] * 255), int(aura[2] * 255)),
                )
            elif outcome == "awakening" and prompt_lines:
                self._draw_dialogue_card("friend", prompt_lines, (70, 215, 235))
            elif any(prompt_lines):
                self._draw_bottom_banner([line for line in prompt_lines if line])
            if panel.hunt is not None and not self._paused and panel.clue_card is None:
                draw_angle_meter(self._hud_surface, self._font_sm, panel.hunt.match, panel.hunt.hold)
            if panel.clue_card is not None and not self._paused:
                draw_clue_card(
                    self._hud_surface, self._font_md, self._font_sm, panel.clue_card, panel.clue_card_text
                )
            if panel.flash_kind is not None:
                draw_flash(
                    self._hud_surface,
                    self._fonts(),
                    panel.flash_kind,
                    panel.flash_strength,
                    left=self._total - self._debunked,
                )

            if ended:
                now = pygame.time.get_ticks() * 0.001
                if self._ending_since is None:
                    self._ending_since = now
                self._draw_ending_screen(cx, cy, outcome, ending_fade(now - self._ending_since))
            else:
                self._ending_since = None

        if self._paused:
            self._draw_pause_screen(cy)
        self._draw_effect_legend()

        raw = pygame.image.tobytes(self._hud_surface, "RGBA", True)
        self._hud_tex.write(raw)
        self._hud_tex.use(0)
        self._hud_prog["u_hud"].value = 0
        self._hud_vao.render(moderngl.TRIANGLES)

    def toggle_effect(self, key: str) -> bool:
        """Handle a graphics function key (F1, F2, F4-F9)."""
        return self.settings.toggle(key, pygame.time.get_ticks() * 0.001)

    def _draw_effect_legend(self) -> None:
        lines = self.settings.legend(pygame.time.get_ticks() * 0.001)
        if not lines:
            return
        box = pygame.Surface((390, 40 + 24 * len(lines)), pygame.SRCALPHA)
        pygame.draw.rect(box, (8, 10, 18, 225), box.get_rect(), border_radius=10)
        box.blit(self._font_xs.render("TÉCNICAS GRÁFICAS  (F1 fija el panel)", True, (255, 210, 110)), (14, 10))
        for row, (text, enabled) in enumerate(lines):
            color = (140, 240, 185) if enabled else (255, 130, 120)
            box.blit(fit_text(self._font_xs, text, color, 362), (14, 36 + row * 24))
        self._hud_surface.blit(box, (self.width - 406, 96))

    def toggle_fullscreen(self) -> None:
        """Switch between the window and the whole desktop; the picture is scaled."""
        window = pygame.Window.from_display_module()
        if self._fullscreen:
            window.set_windowed()
        else:
            window.set_fullscreen(desktop=True)
        self._fullscreen = not self._fullscreen

    def _use_screen(self) -> None:
        self.ctx.screen.use()
        if not self._fullscreen:
            self.ctx.viewport = (0, 0, self.width, self.height)
            return
        size = pygame.display.get_window_size()
        # Paint the side bars black before drawing inside them.
        self.ctx.viewport = (0, 0, *size)
        self.ctx.clear(0.0, 0.0, 0.0, 1.0)
        self.ctx.viewport = fit_viewport((self.width, self.height), size)

    def _fonts(self) -> Fonts:
        return Fonts(xs=self._font_xs, sm=self._font_sm, md=self._font_md, lg=self._font_lg)

    def _draw_pause_screen(self, cy: int) -> None:
        shade = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        shade.fill((8, 9, 16, 228))
        self._hud_surface.blit(shade, (0, 0))
        title = self._font_lg.render("PAUSA", True, (255, 210, 110))
        self._hud_surface.blit(title, ((self.width - title.get_width()) // 2, 46))
        bottom = draw_rules_card(self._hud_surface, self._fonts(), 104)
        rows = (
            (self._font_md, "[ESC] Continuar    [R] Reiniciar    [Q] Salir    [F11] Pantalla completa", (240, 240, 245), 22),
            (self._font_sm, "WASD mover · Shift correr · Mouse mirar · F Vista del Miedo", (190, 195, 215), 66),
            (self._font_sm, "F1 a F9: activar y desactivar técnicas gráficas", (228, 196, 128), 98),
        )
        for font, text, color, offset in rows:
            surface = font.render(text, True, color)
            self._hud_surface.blit(surface, ((self.width - surface.get_width()) // 2, bottom + offset))

    def _draw_title_screen(self, cx: int, cy: int) -> None:
        if self._title_art is not None:
            self._hud_surface.blit(self._title_art, (0, 0))
            scrim = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            scrim.fill((8, 9, 18, 155))
            self._hud_surface.blit(scrim, (0, 0))
        else:
            self._hud_surface.fill((10, 11, 20, 235))

        title = self._font_lg.render("CHENGHU", True, (255, 210, 110))
        sub = self._font_pinyin.render(
            "Tres personas hacen un tigre · Sān rén chéng hǔ", True, (225, 215, 195)
        )
        self._hud_surface.blit(title, ((self.width - title.get_width()) // 2, 42))
        self._hud_surface.blit(sub, ((self.width - sub.get_width()) // 2, 94))
        bottom = draw_rules_card(self._hud_surface, self._fonts(), 140)

        keys = self._font_sm.render(
            "WASD mover · Mouse mirar · Shift correr · F Vista del Miedo · E usar · F11 pantalla completa", True, (190, 195, 215)
        )
        self._hud_surface.blit(keys, ((self.width - keys.get_width()) // 2, bottom + 18))
        self._draw_name_field(bottom + 50)
        cta = self._font_md.render("[ Pulsa ENTER para despertar ]", True, (90, 245, 185))
        self._hud_surface.blit(cta, ((self.width - cta.get_width()) // 2, bottom + 106))

    def _draw_name_field(self, top: int) -> None:
        box = pygame.Rect((self.width - 440) // 2, top, 440, 42)
        pygame.draw.rect(self._hud_surface, (14, 15, 28, 235), box, border_radius=8)
        pygame.draw.rect(self._hud_surface, (255, 210, 110), box, 2, border_radius=8)
        name = self._hud.player_name
        caret = "_" if pygame.time.get_ticks() // 500 % 2 else " "
        text = self._font_md.render(
            name + caret if name else "Escribe tu nombre",
            True,
            (245, 240, 225) if name else (150, 152, 175),
        )
        self._hud_surface.blit(text, text.get_rect(center=box.center))

    def _draw_top_bar(
        self, voices: int, rem: float, debunked: int, total: int, fear: bool
    ) -> None:
        bar = pygame.Surface((self.width, 52), pygame.SRCALPHA)
        bar.fill((10, 11, 20, 205))
        pygame.draw.line(bar, (220, 175, 90, 90), (0, 51), (self.width, 51), 1)
        self._hud_surface.blit(bar, (0, 0))
        mins, secs = divmod(math.ceil(rem), 60)
        x = 24
        for text, color in (
            (f"TIEMPO {mins:02d}:{secs:02d}", (255, 120, 105) if rem <= 60 else (245, 240, 230)),
            (f"TESTIGOS DESMENTIDOS {debunked}/{total}", (140, 245, 190)),
            ("PERSONAS CONVENCIDAS", (255, 175, 120)),
        ):
            surface = self._font_sm.render(text, True, color)
            self._hud_surface.blit(surface, (x, 15))
            x += surface.get_width() + 34
        x -= 24
        for slot in range(3):
            filled = slot < voices
            color = (255, 105, 80) if filled else (110, 112, 130)
            pygame.draw.rect(self._hud_surface, color, (x + slot * 30, 19, 24, 14), 0 if filled else 2, 4)
        ctrl = "VISTA DEL MIEDO activa" if fear else "F Vista del Miedo · ESC Reglas"
        cs = self._font_xs.render(ctrl, True, (175, 180, 200))
        self._hud_surface.blit(cs, (self.width - cs.get_width() - 22, 17))

    def _draw_compass(
        self,
        outcome: str,
        player_pos: tuple[float, float, float],
        yaw_deg: float,
        sector_states: dict[str, str],
        layouts: list[
            tuple[
                str,
                tuple[float, float, float],
                tuple[float, float, float],
                tuple[float, float, float],
                tuple[float, float, float],
            ]
        ],
        friend_pos: tuple[float, float, float],
        gate_pos: tuple[float, float, float],
    ) -> None:
        target_label: str | None = None
        target_pos: tuple[float, float, float] | None = None
        if outcome == "awakening":
            target_label, target_pos = "Habla con tu amigo", friend_pos
        elif outcome == "climax_chase":
            target_label, target_pos = "PORTÓN VERDE", gate_pos
        elif outcome == "in_progress":
            objective = next_objective(
                [layout[0] for layout in layouts], sector_states, self._hud.heard, self._hud.solved
            )
            for sid, _, clue, _, witness in layouts:
                if objective is None or sid != objective[0]:
                    continue
                es_name = SECTOR_LABELS_ES.get(sid, sid.upper())
                if objective[1] == "listen":
                    target_label, target_pos = f"Paso 1 de 4: escucha al testigo de {es_name}", witness
                elif objective[1] == "clue":
                    target_label, target_pos = f"Paso 2 de 4: busca la prueba en {es_name}", clue
                elif objective[1] == "angle":
                    # Points at the proof; only the hint gives the spot away.
                    spot = clue
                    if self._hud.hunt and self._hud.hunt.hint:
                        spot = next(
                            (
                                (v.spot[0], 0.0, v.spot[1])
                                for v in self._hud.viewpoints
                                if v.sector_id == sid
                            ),
                            clue,
                        )
                    target_label, target_pos = "Paso 3 de 4: encuentra el ángulo", spot
                else:
                    who = WITNESS_NAMES_ES.get(sid, "el testigo")
                    target_label = f"Paso 4 de 4: vuelve con {who}, ya tienes la prueba"
                    target_pos = witness
        if target_label is None or target_pos is None:
            return
        dx, dz = target_pos[0] - player_pos[0], target_pos[2] - player_pos[2]
        dist = math.hypot(dx, dz)
        desired = math.degrees(math.atan2(dx, dz)) % 360.0
        rel = (desired - yaw_deg + 180.0) % 360.0 - 180.0
        arrow = "↑" if abs(rel) <= 35 else ("↓" if abs(rel) >= 145 else ("←" if rel > 0 else "→"))
        col = (90, 245, 175) if outcome == "climax_chase" else (250, 215, 120)
        s = self._font_sm.render(f"{arrow}  {target_label} ({dist:.0f} m)", True, col)
        x = (self.width - s.get_width()) // 2
        pill = pygame.Surface((s.get_width() + 28, s.get_height() + 8), pygame.SRCALPHA)
        pygame.draw.rect(pill, (10, 12, 22, 215), pill.get_rect(), border_radius=10)
        self._hud_surface.blit(pill, (x - 14, 56))
        self._hud_surface.blit(s, (x, 60))

    def _draw_dialogue_card(
        self, portrait_key: str, lines: list[str], border_rgb: tuple[int, int, int]
    ) -> None:
        w, h = self.width - 120, 210
        x0, y0 = 60, self.height - h - 24
        card = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(card, (10, 12, 22, 232), card.get_rect(), border_radius=14)
        pygame.draw.rect(card, (*border_rgb, 200), card.get_rect(), 2, border_radius=14)
        self._hud_surface.blit(card, (x0, y0))

        text_x = x0 + 24
        portrait = self._portraits.get(portrait_key)
        if portrait is not None:
            self._hud_surface.blit(portrait, (x0 + 18, y0 + 20))
            pygame.draw.rect(
                self._hud_surface, (*border_rgb, 230), (x0 + 18, y0 + 20, 170, 170), 2, border_radius=8
            )
            text_x = x0 + 210

        room = x0 + w - text_x - 24
        y = y0 + 24
        for index, line in enumerate(lines):
            color = border_rgb if index == 0 else (245, 240, 230)
            for part in wrap_text(self._font_sm, line, room):
                self._hud_surface.blit(self._font_sm.render(part, True, color), (text_x, y))
                y += 28
            y += 10

    def _draw_bottom_banner(self, lines: list[str]) -> None:
        room = self.width - 210
        wrapped = [part for line in lines for part in wrap_text(self._font_sm, line, room)]
        h = 26 + len(wrapped) * 30
        box = pygame.Surface((self.width - 160, h), pygame.SRCALPHA)
        pygame.draw.rect(box, (10, 12, 22, 215), box.get_rect(), border_radius=10)
        pygame.draw.rect(box, (220, 175, 90, 110), box.get_rect(), 1, border_radius=10)
        y0 = self.height - h - 24
        self._hud_surface.blit(box, (80, y0))
        for idx, line in enumerate(wrapped):
            s = self._font_sm.render(line, True, (245, 236, 210))
            self._hud_surface.blit(s, (104, y0 + 14 + idx * 30))

    def _draw_ending_screen(self, cx: int, cy: int, outcome: str, opacity: float) -> None:
        if opacity <= 0.0:
            return
        title, lesson, color = ending_copy(outcome, self._voices)
        room = self.width - 80
        ts = fit_text(self._font_lg, title, color, room)
        ls = fit_text(self._font_md, lesson, (240, 240, 245), room)
        why = [
            part for line in self._hud.ending_lines for part in wrap_text(self._font_sm, line, room)
        ]
        elapsed = int(max(0.0, 300.0 - self._remaining_sec))
        score = (
            f"Escenas resueltas: {self._debunked}/{self._total}   ·   "
            f"Personas convencidas: {self._voices} de 3   ·   Tiempo: {elapsed // 60:02d}:{elapsed % 60:02d}"
        )
        proverb = fit_text(self._font_sm, f"«{PROVERB}»", (255, 210, 110), room)
        rows = [(ts, cy - 185), (ls, cy - 122), (proverb, cy - 78)]
        y = cy - 30
        for index, line in enumerate(why):
            rows.append((self._font_sm.render(line, True, color if index == 0 else (240, 240, 245)), y))
            y += 30
        rows.append((fit_text(self._font_sm, score, (228, 196, 128), room), y + 22))
        again = "Pulsa [R] para jugar otra vez  |  [Q] para Salir"
        rows.append((self._font_sm.render(again, True, (185, 190, 210)), y + 66))
        # Subtitles of the narrator.
        story_y = y + 108
        for part in wrap_text(self._font_xs, self._hud.ending_story, min(room, 980)):
            rows.append((self._font_xs.render(part, True, (228, 214, 180)), story_y))
            story_y += 22
        # The scene keeps playing behind: only the text gets a dark backing.
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((8, 9, 16, int(35 * opacity)))
        self._hud_surface.blit(overlay, (0, 0))
        widest = max(surface.get_width() for surface, _ in rows)
        top = min(row_y for _, row_y in rows) - 24
        bottom = max(row_y + surface.get_height() for surface, row_y in rows) + 20
        backing = pygame.Surface((min(widest + 64, self.width - 16), bottom - top), pygame.SRCALPHA)
        pygame.draw.rect(backing, (8, 9, 16, int(140 * opacity)), backing.get_rect(), border_radius=18)
        self._hud_surface.blit(backing, ((self.width - backing.get_width()) // 2, top))
        for surface, row_y in rows:
            surface.set_alpha(int(255 * opacity))
            self._hud_surface.blit(surface, ((self.width - surface.get_width()) // 2, row_y))

    def close(self) -> None:
        pygame.quit()
