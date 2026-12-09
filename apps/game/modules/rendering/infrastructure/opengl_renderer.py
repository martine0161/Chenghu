"""PyGame-ce + PyOpenGL 3D Story Mode renderer with textured world, .obj props, and F3 debug."""

from __future__ import annotations

import math
from pathlib import Path

import pygame
from OpenGL.GL import (
    GL_AMBIENT_AND_DIFFUSE,
    GL_BLEND,
    GL_COLOR_BUFFER_BIT,
    GL_COLOR_MATERIAL,
    GL_COMPILE,
    GL_DEPTH_BUFFER_BIT,
    GL_DEPTH_TEST,
    GL_DIFFUSE,
    GL_EXP2,
    GL_FOG,
    GL_FOG_COLOR,
    GL_FOG_DENSITY,
    GL_FOG_MODE,
    GL_FRONT_AND_BACK,
    GL_LIGHT0,
    GL_LIGHT1,
    GL_LIGHT2,
    GL_LIGHT3,
    GL_LIGHTING,
    GL_LINE_LOOP,
    GL_LINEAR,
    GL_LINEAR_ATTENUATION,
    GL_LINES,
    GL_MODELVIEW,
    GL_NORMALIZE,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_POINTS,
    GL_POSITION,
    GL_PROJECTION,
    GL_QUADRATIC_ATTENUATION,
    GL_QUADS,
    GL_REPEAT,
    GL_RGBA,
    GL_SRC_ALPHA,
    GL_TEXTURE_2D,
    GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER,
    GL_TEXTURE_WRAP_S,
    GL_TEXTURE_WRAP_T,
    GL_TRIANGLE_FAN,
    GL_TRIANGLES,
    GL_UNSIGNED_BYTE,
    glBegin,
    glBindTexture,
    glBlendFunc,
    glCallList,
    glClear,
    glClearColor,
    glColor3f,
    glColor4f,
    glColorMaterial,
    glDisable,
    glEnable,
    glEnd,
    glEndList,
    glFogf,
    glFogfv,
    glFogi,
    glGenLists,
    glGenTextures,
    glLightf,
    glLightfv,
    glLoadIdentity,
    glMatrixMode,
    glNewList,
    glNormal3f,
    glOrtho,
    glPointSize,
    glPopMatrix,
    glPushMatrix,
    glRotatef,
    glTexCoord2f,
    glTexImage2D,
    glTexParameteri,
    glTranslatef,
    glVertex2f,
    glVertex3f,
    glViewport,
)
from OpenGL.GLU import gluPerspective

from .obj_loader import compute_face_normal, load_obj, normalize_mesh

STATE_COLORS: dict[str, tuple[float, float, float]] = {
    "pending": (0.95, 0.65, 0.15),
    "clue_found": (0.95, 0.95, 0.45),
    "debunked": (0.20, 0.85, 0.95),
    "panicked": (0.95, 0.15, 0.15),
}

AURA_COLORS: dict[str, tuple[float, float, float, float]] = {
    "prejudice": (0.95, 0.85, 0.15, 0.35),
    "gossip": (0.95, 0.20, 0.20, 0.35),
    "condemnation": (0.70, 0.25, 0.95, 0.35),
}

ASSETS_DIR = Path(__file__).resolve().parents[3] / "assets"


class OpenGLStoryRenderer:
    """Renders Story Mode 3D street, Fear Vision, .obj props, 3-stage Tiger, and F3 debug."""

    def __init__(
        self, width: int = 1280, height: int = 720, *, hidden: bool = False
    ) -> None:
        self.width = width
        self.height = height
        self.debug_mode = False
        self._hidden = hidden
        self._cursor_grabbed = False
        pygame.init()
        flags = pygame.DOUBLEBUF | pygame.OPENGL | (pygame.HIDDEN if hidden else 0)
        pygame.display.set_mode((width, height), flags)
        pygame.display.set_caption("CHENGHU — Tres personas hacen un tigre")

        self._font_sm = pygame.font.SysFont("consolas", 15)
        self._font = pygame.font.SysFont("consolas", 19, bold=True)
        self._font_big = pygame.font.SysFont("consolas", 34, bold=True)
        self._hud_surface = pygame.Surface((width, height), pygame.SRCALPHA)
        self._hud_tex = glGenTextures(1)

        self._tex_street = self._load_repeating_texture(ASSETS_DIR / "images" / "street_cobble.jpg")
        self._tex_wood = self._load_repeating_texture(ASSETS_DIR / "images" / "stall_wood.jpg")
        self._tex_wall = self._load_repeating_texture(ASSETS_DIR / "images" / "wall_stucco.jpg")

        self._list_lamp = self._load_obj_display_list(
            ASSETS_DIR / "models" / "street_lamp.obj", target_height=7.8
        )
        self._list_vase = self._load_obj_display_list(
            ASSETS_DIR / "models" / "ceramic_vase.obj", target_height=0.95
        )
        self._list_bench = self._load_obj_display_list(
            ASSETS_DIR / "models" / "wooden_bench.obj", target_height=1.0
        )
        self._stars: list[tuple[float, float, float]] = [
            (
                math.cos(i * 2.39996) * (25.0 + (i % 45)),
                24.0 + (i % 18),
                math.sin(i * 2.39996) * (35.0 + (i % 40)),
            )
            for i in range(140)
        ]

        glViewport(0, 0, width, height)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_FOG)
        glFogi(GL_FOG_MODE, GL_EXP2)
        glEnable(GL_NORMALIZE)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (0.95, 0.92, 0.88, 1.0))

    def toggle_debug(self) -> bool:
        """Toggle F3 spatial debug overlay (colliders, radii, coordinates)."""
        self.debug_mode = not self.debug_mode
        return self.debug_mode

    def _load_repeating_texture(self, path: Path) -> int | None:
        if not path.exists():
            return None
        try:
            surf = pygame.image.load(str(path)).convert_alpha()
            raw = pygame.image.tobytes(surf, "RGBA", True)
            tex_id = int(glGenTextures(1))
            glBindTexture(GL_TEXTURE_2D, tex_id)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
            glTexImage2D(
                GL_TEXTURE_2D,
                0,
                GL_RGBA,
                surf.get_width(),
                surf.get_height(),
                0,
                GL_RGBA,
                GL_UNSIGNED_BYTE,
                raw,
            )
            return tex_id
        except (pygame.error, OSError):
            return None

    def _load_obj_display_list(self, path: Path, target_height: float) -> int | None:
        if not path.exists():
            return None
        try:
            mesh = normalize_mesh(load_obj(path), target_height=target_height)
            if not mesh.faces:
                return None
            list_id = int(glGenLists(1))
            glNewList(list_id, GL_COMPILE)
            glBegin(GL_TRIANGLES)
            for i0, i1, i2 in mesh.faces:
                v0, v1, v2 = mesh.vertices[i0], mesh.vertices[i1], mesh.vertices[i2]
                nx, ny, nz = compute_face_normal(v0, v1, v2)
                glNormal3f(nx, ny, nz)
                glVertex3f(*v0)
                glVertex3f(*v1)
                glVertex3f(*v2)
            glEnd()
            glEndList()
            return list_id
        except (OSError, ValueError, IndexError):
            return None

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
    ) -> None:
        self._sync_cursor(started, outcome)
        self._apply_reactive_fog(belief_voices, fear_vision, outcome)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(70.0, self.width / self.height, 0.1, 120.0)

        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        glRotatef(roll_deg, 0.0, 0.0, 1.0)
        glRotatef(-pitch_deg, 1.0, 0.0, 0.0)
        glRotatef(180.0 - yaw_deg, 0.0, 1.0, 0.0)
        glTranslatef(-player_pos[0], -player_pos[1], -player_pos[2])

        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glLightfv(GL_LIGHT0, GL_POSITION, (player_pos[0], 12.0, player_pos[2] + 6.0, 1.0))
        self._apply_lantern_lights(layouts, sector_states)

        self._draw_sky(outcome, belief_voices)
        self._draw_street_and_walls(walls)
        self._draw_gate(gate_pos)
        self._draw_street_props()

        # Friend NPC at market entrance
        self._draw_blob_shadow(friend_pos[0], friend_pos[2], 0.7)
        self._draw_humanoid(
            friend_pos[0], friend_pos[2], (0.25, 0.78, 0.65), fear_vision, (0.2, 0.7, 1.0, 0.3)
        )

        ticks = pygame.time.get_ticks()
        for sector_id, lantern, clue, decoy, witness in layouts:
            state = sector_states.get(sector_id, "pending")
            color = STATE_COLORS.get(state, (1.0, 1.0, 1.0))
            self._draw_lantern(lantern, color)

            if state == "pending":
                bob = 0.85 + 0.12 * math.sin(ticks * 0.005)
                if fear_vision:
                    clue_color = (0.2, 1.0, 0.9)
                    decoy_color = (0.45, 0.40, 0.50)
                else:
                    # Without Fear Vision, clue and decoy look identical
                    clue_color = (0.58, 0.56, 0.52)
                    decoy_color = (0.58, 0.56, 0.52)

                self._draw_box(clue[0], bob, clue[2], 0.65, 0.65, 0.65, clue_color)
                self._draw_box(decoy[0], bob, decoy[2], 0.65, 0.65, 0.65, decoy_color)
                if fear_vision:
                    glEnable(GL_BLEND)
                    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
                    self._draw_box_rgba(clue[0], bob, clue[2], 1.1, 1.1, 1.1, (0.2, 1.0, 0.9, 0.28))
                    glDisable(GL_BLEND)

            aura = AURA_COLORS.get(sector_id, (1.0, 0.3, 0.3, 0.3))
            if state == "debunked":
                aura = (0.2, 0.85, 0.95, 0.2)
            self._draw_blob_shadow(witness[0], witness[2], 0.7)
            self._draw_humanoid(witness[0], witness[2], color, fear_vision, aura)

        if tiger_stage >= 2:
            self._draw_blob_shadow(tiger_pos[0], tiger_pos[2], 1.45)
        self._draw_tiger_stage(tiger_stage, tiger_pos, player_pos, ticks)
        for light_id in (GL_LIGHT1, GL_LIGHT2, GL_LIGHT3):
            glDisable(light_id)
        glDisable(GL_LIGHTING)

        if self.debug_mode:
            self._draw_debug_overlay_3d(walls, layouts, gate_pos)

        self._draw_hud(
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
        )
        pygame.display.flip()

    def _sync_cursor(self, started: bool, outcome: str) -> None:
        if self._hidden:
            return
        ended = outcome in ("victory_full", "victory_bitter", "defeat_caught", "defeat_timeout")
        should_grab = started and not ended
        if should_grab != self._cursor_grabbed:
            pygame.event.set_grab(should_grab)
            pygame.mouse.set_visible(not should_grab)
            self._cursor_grabbed = should_grab

    @staticmethod
    def _objective_compass_text(
        *,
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
    ) -> str | None:
        target_label: str | None = None
        target_pos: tuple[float, float, float] | None = None
        if outcome == "awakening":
            target_label, target_pos = "AMIGO", friend_pos
        elif outcome == "climax_chase":
            target_label, target_pos = "PORTÓN VERDE", gate_pos
        elif outcome == "in_progress":
            for sector_id, _, clue, _, witness in layouts:
                st = sector_states.get(sector_id, "pending")
                if st == "pending":
                    target_label, target_pos = f"ESCENA ({sector_id.upper()})", clue
                    break
                if st == "clue_found":
                    target_label, target_pos = f"TESTIGO ({sector_id.upper()})", witness
                    break
        if target_label is None or target_pos is None:
            return None
        dx = target_pos[0] - player_pos[0]
        dz = target_pos[2] - player_pos[2]
        dist = math.hypot(dx, dz)
        desired_yaw = math.degrees(math.atan2(dx, dz)) % 360.0
        rel = (desired_yaw - yaw_deg + 180.0) % 360.0 - 180.0
        if abs(rel) <= 35.0:
            arrow = "↑ ADELANTE"
        elif abs(rel) >= 145.0:
            arrow = "↓ ATRÁS"
        elif rel > 0.0:
            arrow = "← IZQUIERDA"
        else:
            arrow = "→ DERECHA"
        return f"OBJETIVO: {target_label} {arrow} ({dist:.1f}m)"

    def _apply_lantern_lights(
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
        sector_states: dict[str, str],
    ) -> None:
        light_ids = (GL_LIGHT1, GL_LIGHT2, GL_LIGHT3)
        for light_id, (sector_id, lantern, _, _, _) in zip(light_ids, layouts, strict=False):
            state = sector_states.get(sector_id, "pending")
            col = STATE_COLORS.get(state, (1.0, 0.85, 0.5))
            glEnable(light_id)
            glLightfv(light_id, GL_POSITION, (lantern[0], 7.0, lantern[2], 1.0))
            glLightfv(light_id, GL_DIFFUSE, (col[0] * 0.9, col[1] * 0.9, col[2] * 0.9, 1.0))
            glLightf(light_id, GL_LINEAR_ATTENUATION, 0.08)
            glLightf(light_id, GL_QUADRATIC_ATTENUATION, 0.015)

    def _draw_sky(self, outcome: str, belief_voices: int) -> None:
        glDisable(GL_LIGHTING)
        glDisable(GL_FOG)
        if outcome in ("victory_full", "victory_bitter"):
            # Warm rising sun on the horizon at dawn
            glColor3f(1.0, 0.78, 0.42)
            self._draw_disc(0.0, 14.0, -58.0, 4.5, vertical=True)
        else:
            # Night starfield + dim moon (dims as rumor escalates)
            glPointSize(2.0)
            star_alpha = 0.85 if belief_voices <= 1 else 0.45
            glColor3f(star_alpha, star_alpha, min(1.0, star_alpha + 0.1))
            glBegin(GL_POINTS)
            for sx, sy, sz in self._stars:
                glVertex3f(sx, sy, sz)
            glEnd()
            moon_col = (0.85, 0.88, 0.95) if belief_voices < 3 else (0.85, 0.25, 0.22)
            glColor3f(*moon_col)
            self._draw_disc(-14.0, 26.0, -55.0, 2.4, vertical=True)
        glEnable(GL_FOG)
        glEnable(GL_LIGHTING)

    def _draw_blob_shadow(self, cx: float, cz: float, radius: float) -> None:
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glColor4f(0.02, 0.02, 0.04, 0.45)
        self._draw_disc(cx, 0.02, cz, radius, vertical=False)
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)

    @staticmethod
    def _draw_disc(
        cx: float, cy: float, cz: float, radius: float, *, vertical: bool
    ) -> None:
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(cx, cy, cz)
        for i in range(21):
            a = (i / 20.0) * math.tau
            if vertical:
                glVertex3f(cx + math.cos(a) * radius, cy + math.sin(a) * radius, cz)
            else:
                glVertex3f(cx + math.cos(a) * radius, cy, cz + math.sin(a) * radius)
        glEnd()

    def _draw_lantern(
        self, lantern: tuple[float, float, float], color: tuple[float, float, float]
    ) -> None:
        if self._list_lamp is not None:
            glPushMatrix()
            glTranslatef(lantern[0], 0.0, lantern[2])
            glColor3f(0.22, 0.24, 0.28)
            glCallList(self._list_lamp)
            glPopMatrix()
            self._draw_box(lantern[0], 7.4, lantern[2], 0.55, 0.55, 0.55, color)
        else:
            self._draw_box(lantern[0], 3.8, lantern[2], 0.4, 7.6, 0.4, color)
            self._draw_box(lantern[0], 7.8, lantern[2], 1.1, 0.7, 1.1, color)

    def _draw_street_props(self) -> None:
        if self._list_vase is not None:
            for vx, vz in ((2.6, -7.8), (-2.6, -6.2), (3.1, -9.0)):
                glPushMatrix()
                glTranslatef(vx, 0.0, vz)
                glColor3f(0.68, 0.42, 0.28)
                glCallList(self._list_vase)
                glPopMatrix()
        if self._list_bench is not None:
            for bx, bz, rot in ((-5.2, 10.5, 90.0), (5.2, -3.0, -90.0)):
                glPushMatrix()
                glTranslatef(bx, 0.0, bz)
                glRotatef(rot, 0.0, 1.0, 0.0)
                glColor3f(0.45, 0.30, 0.20)
                glCallList(self._list_bench)
                glPopMatrix()

    def _draw_humanoid(
        self,
        x: float,
        z: float,
        color: tuple[float, float, float],
        fear_vision: bool,
        aura_rgba: tuple[float, float, float, float],
    ) -> None:
        self._draw_box(x, 0.9, z, 0.75, 1.4, 0.55, color)
        self._draw_box(x, 1.9, z, 0.5, 0.5, 0.5, (0.92, 0.85, 0.78))
        if fear_vision:
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            self._draw_box_rgba(x, 1.25, z, 1.35, 2.3, 1.35, aura_rgba)
            glDisable(GL_BLEND)

    def _apply_reactive_fog(self, belief_voices: int, fear_vision: bool, outcome: str) -> None:
        if outcome in ("victory_full", "victory_bitter"):
            fog_color = (0.35, 0.28, 0.22, 1.0)
            density = 0.015
        elif fear_vision:
            fog_color = (0.08, 0.05, 0.18, 1.0)
            density = 0.03
        elif belief_voices <= 1:
            fog_color = (0.05, 0.07, 0.14, 1.0)
            density = 0.032
        elif belief_voices == 2:
            fog_color = (0.24, 0.04, 0.06, 1.0)
            density = 0.065
        else:
            fog_color = (0.12, 0.01, 0.02, 1.0)
            density = 0.095
        glClearColor(*fog_color)
        glFogfv(GL_FOG_COLOR, fog_color)
        glFogf(GL_FOG_DENSITY, density)

    def _draw_street_and_walls(
        self, walls: list[tuple[float, float, float, float, float]]
    ) -> None:
        if self._tex_street is not None:
            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, self._tex_street)
            glColor3f(0.65, 0.65, 0.70)
        else:
            glColor3f(0.13, 0.13, 0.17)

        glBegin(GL_QUADS)
        glNormal3f(0.0, 1.0, 0.0)
        glTexCoord2f(0.0, 0.0); glVertex3f(-10.0, 0.0, -28.0)
        glTexCoord2f(5.0, 0.0); glVertex3f(10.0, 0.0, -28.0)
        glTexCoord2f(5.0, 14.0); glVertex3f(10.0, 0.0, 26.0)
        glTexCoord2f(0.0, 14.0); glVertex3f(-10.0, 0.0, 26.0)
        glEnd()
        if self._tex_street is not None:
            glDisable(GL_TEXTURE_2D)

        wall_color = (0.55, 0.52, 0.56) if self._tex_wall is not None else (0.17, 0.16, 0.20)
        self._draw_textured_box(0.0, 2.0, -27.5, 20.0, 4.0, 1.0, wall_color, self._tex_wall)
        self._draw_textured_box(-9.5, 2.0, -1.0, 1.0, 4.0, 54.0, wall_color, self._tex_wall)
        self._draw_textured_box(9.5, 2.0, -1.0, 1.0, 4.0, 54.0, wall_color, self._tex_wall)

        stall_color = (0.72, 0.62, 0.52) if self._tex_wood is not None else (0.25, 0.19, 0.16)
        for cx, cz, sx, sz, h in walls:
            self._draw_textured_box(cx, h * 0.5, cz, sx, h, sz, stall_color, self._tex_wood)

    def _draw_gate(self, gate_pos: tuple[float, float, float]) -> None:
        gx, _, gz = gate_pos
        gate_color = (0.15, 0.85, 0.55)
        self._draw_box(gx - 2.0, 2.2, gz, 0.6, 4.4, 0.6, gate_color)
        self._draw_box(gx + 2.0, 2.2, gz, 0.6, 4.4, 0.6, gate_color)
        self._draw_box(gx, 4.2, gz, 4.6, 0.6, 0.6, gate_color)

    def _draw_tiger_stage(
        self,
        stage: int,
        pos: tuple[float, float, float],
        player_pos: tuple[float, float, float],
        ticks: int,
    ) -> None:
        tx, _, tz = pos
        yaw = math.degrees(math.atan2(player_pos[0] - tx, player_pos[2] - tz))
        glPushMatrix()
        glTranslatef(tx, 0.0, tz)
        glRotatef(yaw, 0.0, 1.0, 0.0)

        if stage == 1:
            self._draw_box(-0.35, 1.6, 0.0, 0.26, 0.18, 0.15, (1.0, 0.85, 0.2))
            self._draw_box(0.35, 1.6, 0.0, 0.26, 0.18, 0.15, (1.0, 0.85, 0.2))
        elif stage == 2:
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            self._draw_box_rgba(0.0, 1.1, 0.0, 1.5, 1.8, 2.6, (0.15, 0.02, 0.05, 0.45))
            glDisable(GL_BLEND)
            self._draw_box(-0.35, 1.65, 1.3, 0.24, 0.18, 0.15, (1.0, 0.3, 0.2))
            self._draw_box(0.35, 1.65, 1.3, 0.24, 0.18, 0.15, (1.0, 0.3, 0.2))
        else:
            pulse = 0.8 + 0.2 * math.sin(ticks * 0.012)
            body_col = (0.85 * pulse, 0.28, 0.08)
            stripe_col = (0.12, 0.04, 0.04)
            self._draw_box(0.0, 1.15, 0.0, 1.3, 1.0, 2.4, body_col)
            self._draw_box(0.0, 1.18, -0.5, 1.34, 1.04, 0.25, stripe_col)
            self._draw_box(0.0, 1.18, 0.3, 1.34, 1.04, 0.25, stripe_col)
            self._draw_box(0.0, 1.6, 1.45, 0.95, 0.85, 0.85, body_col)
            self._draw_box(-0.32, 2.1, 1.35, 0.22, 0.25, 0.18, stripe_col)
            self._draw_box(0.32, 2.1, 1.35, 0.22, 0.25, 0.18, stripe_col)
            self._draw_box(0.0, 1.45, 1.95, 0.55, 0.4, 0.35, (0.95, 0.65, 0.45))
            self._draw_box(-0.26, 1.72, 1.88, 0.2, 0.16, 0.08, (1.0, 0.95, 0.2))
            self._draw_box(0.26, 1.72, 1.88, 0.2, 0.16, 0.08, (1.0, 0.95, 0.2))
            for lx in (-0.45, 0.45):
                for lz in (-0.85, 0.85):
                    self._draw_box(lx, 0.45, lz, 0.32, 0.9, 0.32, body_col)
            self._draw_box(0.0, 1.35, -1.65, 0.2, 0.2, 1.1, stripe_col)

        glPopMatrix()

    def _draw_textured_box(
        self,
        cx: float,
        cy: float,
        cz: float,
        sx: float,
        sy: float,
        sz: float,
        color: tuple[float, float, float],
        tex_id: int | None,
    ) -> None:
        if tex_id is None:
            self._draw_box(cx, cy, cz, sx, sy, sz, color)
            return
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, tex_id)
        self._draw_box_rgba(cx, cy, cz, sx, sy, sz, (*color, 1.0), tex_repeat=2.0)
        glDisable(GL_TEXTURE_2D)

    def _draw_box(
        self,
        cx: float,
        cy: float,
        cz: float,
        sx: float,
        sy: float,
        sz: float,
        color: tuple[float, float, float],
    ) -> None:
        self._draw_box_rgba(cx, cy, cz, sx, sy, sz, (color[0], color[1], color[2], 1.0))

    def _draw_box_rgba(
        self,
        cx: float,
        cy: float,
        cz: float,
        sx: float,
        sy: float,
        sz: float,
        rgba: tuple[float, float, float, float],
        *,
        tex_repeat: float = 1.0,
    ) -> None:
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        r = tex_repeat
        glPushMatrix()
        glTranslatef(cx, cy, cz)
        glColor4f(*rgba)
        glBegin(GL_QUADS)
        glNormal3f(0.0, 0.0, 1.0)
        glTexCoord2f(0, 0); glVertex3f(-hx, -hy, hz)
        glTexCoord2f(r, 0); glVertex3f(hx, -hy, hz)
        glTexCoord2f(r, r); glVertex3f(hx, hy, hz)
        glTexCoord2f(0, r); glVertex3f(-hx, hy, hz)

        glNormal3f(0.0, 0.0, -1.0)
        glTexCoord2f(0, 0); glVertex3f(-hx, -hy, -hz)
        glTexCoord2f(0, r); glVertex3f(-hx, hy, -hz)
        glTexCoord2f(r, r); glVertex3f(hx, hy, -hz)
        glTexCoord2f(r, 0); glVertex3f(hx, -hy, -hz)

        glNormal3f(-1.0, 0.0, 0.0)
        glTexCoord2f(0, 0); glVertex3f(-hx, -hy, -hz)
        glTexCoord2f(r, 0); glVertex3f(-hx, -hy, hz)
        glTexCoord2f(r, r); glVertex3f(-hx, hy, hz)
        glTexCoord2f(0, r); glVertex3f(-hx, hy, -hz)

        glNormal3f(1.0, 0.0, 0.0)
        glTexCoord2f(0, 0); glVertex3f(hx, -hy, -hz)
        glTexCoord2f(0, r); glVertex3f(hx, hy, -hz)
        glTexCoord2f(r, r); glVertex3f(hx, hy, hz)
        glTexCoord2f(r, 0); glVertex3f(hx, -hy, hz)

        glNormal3f(0.0, 1.0, 0.0)
        glTexCoord2f(0, 0); glVertex3f(-hx, hy, -hz)
        glTexCoord2f(0, r); glVertex3f(-hx, hy, hz)
        glTexCoord2f(r, r); glVertex3f(hx, hy, hz)
        glTexCoord2f(r, 0); glVertex3f(hx, hy, -hz)

        glNormal3f(0.0, -1.0, 0.0)
        glTexCoord2f(0, 0); glVertex3f(-hx, -hy, -hz)
        glTexCoord2f(r, 0); glVertex3f(hx, -hy, -hz)
        glTexCoord2f(r, r); glVertex3f(hx, -hy, hz)
        glTexCoord2f(0, r); glVertex3f(-hx, -hy, hz)
        glEnd()
        glPopMatrix()

    def _draw_debug_overlay_3d(
        self,
        walls: list[tuple[float, float, float, float, float]],
        layouts: list[
            tuple[
                str,
                tuple[float, float, float],
                tuple[float, float, float],
                tuple[float, float, float],
                tuple[float, float, float],
            ]
        ],
        gate_pos: tuple[float, float, float],
    ) -> None:
        glColor3f(0.95, 0.25, 0.25)
        for cx, cz, sx, sz, h in walls:
            self._draw_wire_box(cx, h * 0.5, cz, sx, h, sz)
        for _, _, clue, decoy, witness in layouts:
            self._draw_debug_circle(clue[0], clue[2], 3.0, (0.2, 0.95, 0.9))
            self._draw_debug_circle(decoy[0], decoy[2], 3.0, (0.7, 0.7, 0.7))
            self._draw_debug_circle(witness[0], witness[2], 3.0, (0.95, 0.8, 0.2))
        self._draw_debug_circle(gate_pos[0], gate_pos[2], 1.6, (0.2, 0.95, 0.4))

    def _draw_wire_box(
        self, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float
    ) -> None:
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        glBegin(GL_LINES)
        for y in (cy - hy, cy + hy):
            glVertex3f(cx - hx, y, cz - hz); glVertex3f(cx + hx, y, cz - hz)
            glVertex3f(cx + hx, y, cz - hz); glVertex3f(cx + hx, y, cz + hz)
            glVertex3f(cx + hx, y, cz + hz); glVertex3f(cx - hx, y, cz + hz)
            glVertex3f(cx - hx, y, cz + hz); glVertex3f(cx - hx, y, cz - hz)
        for x in (cx - hx, cx + hx):
            for z in (cz - hz, cz + hz):
                glVertex3f(x, cy - hy, z); glVertex3f(x, cy + hy, z)
        glEnd()

    def _draw_debug_circle(
        self, cx: float, cz: float, radius: float, color: tuple[float, float, float]
    ) -> None:
        glColor3f(*color)
        glBegin(GL_LINE_LOOP)
        for i in range(24):
            a = (i / 24.0) * math.tau
            glVertex3f(cx + math.cos(a) * radius, 0.05, cz + math.sin(a) * radius)
        glEnd()

    def _draw_hud(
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
    ) -> None:
        self._hud_surface.fill((0, 0, 0, 0))
        cx, cy = self.width // 2, self.height // 2

        if not started:
            self._draw_start_overlay(cx, cy)
            self._blit_hud_texture()
            return

        mins, secs = divmod(int(remaining_sec), 60)
        stage_names = {1: "1/3 (Ojos)", 2: "2/3 (Sombra)", 3: "3/3 (Bestia)"}
        vision_tag = " | VISTA MIEDO: ON" if fear_vision else ""
        top_text = (
            f"TIEMPO {mins:02d}:{secs:02d} | "
            f"TIGRE: {stage_names.get(belief_voices, '3/3')} | "
            f"VERDAD: {debunked_count}/{total_sectors}{vision_tag}"
        )
        bar = pygame.Surface((self.width, 46), pygame.SRCALPHA)
        bar.fill((10, 10, 16, 185))
        self._hud_surface.blit(bar, (0, 0))
        self._hud_surface.blit(self._font.render(top_text, True, (240, 240, 245)), (20, 12))

        controls = "WASD Mover | F Vista Miedo | E Usar | F3 Debug | R Reiniciar"
        c_surf = self._font_sm.render(controls, True, (180, 185, 200))
        self._hud_surface.blit(c_surf, (self.width - c_surf.get_width() - 18, 15))

        compass = self._objective_compass_text(
            outcome=outcome,
            player_pos=player_pos,
            yaw_deg=yaw_deg,
            sector_states=sector_states,
            layouts=layouts,
            friend_pos=friend_pos,
            gate_pos=gate_pos,
        )
        if compass:
            comp_color = (90, 240, 170) if outcome == "climax_chase" else (245, 220, 130)
            comp_surf = self._font_sm.render(compass, True, comp_color)
            self._hud_surface.blit(comp_surf, ((self.width - comp_surf.get_width()) // 2, 52))

        if self.debug_mode:
            dbg = (
                f"DEBUG [F3] | P:({player_pos[0]:.1f},{player_pos[1]:.2f},{player_pos[2]:.1f})"
                f" | Tigre S{tiger_stage}:({tiger_pos[0]:.1f},{tiger_pos[2]:.1f})"
            )
            dbg_surf = self._font_sm.render(dbg, True, (80, 240, 130))
            self._hud_surface.blit(dbg_surf, (20, 52))

        if outcome == "climax_chase":
            warn = f"¡EL TIGRE ES REAL! ¡CORRE AL PORTÓN VERDE! ({climax_remaining_sec:0.1f}s)"
            surf = self._font_big.render(warn, True, (255, 70, 70))
            self._hud_surface.blit(surf, ((self.width - surf.get_width()) // 2, 72))

        pygame.draw.circle(self._hud_surface, (255, 255, 255, 210), (cx, cy), 3)

        if prompt_lines:
            box_h = 30 + len(prompt_lines) * 28
            box = pygame.Surface((self.width - 120, box_h), pygame.SRCALPHA)
            box.fill((12, 12, 18, 215))
            y0 = self.height - box_h - 24
            self._hud_surface.blit(box, (60, y0))
            for idx, line in enumerate(prompt_lines):
                txt = self._font.render(line, True, (245, 235, 200))
                self._hud_surface.blit(txt, (82, y0 + 14 + idx * 28))

        if outcome in ("victory_full", "victory_bitter", "defeat_caught", "defeat_timeout"):
            self._draw_ending_overlay(cx, cy, outcome)

        self._blit_hud_texture()

    def _draw_ending_overlay(self, cx: int, cy: int, outcome: str) -> None:
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((8, 8, 12, 220))
        self._hud_surface.blit(overlay, (0, 0))
        endings = {
            "victory_full": (
                "VICTORIA PLENA — LA VERDAD DISIPÓ EL MIEDO",
                "La mentira muere cuando alguien mira los hechos. No dejaste que tuviera cuerpo.",
                (90, 240, 170),
            ),
            "victory_bitter": (
                "VICTORIA AMARGA — FRENASTE AL TIGRE, PERO QUEDÓ DUDA",
                "Evitaste la tragedia a tiempo, pero una mentira ya echó raíz en el mercado.",
                (255, 215, 100),
            ),
            "defeat_caught": (
                "DERROTA — TRES PERSONAS HICIERON AL TIGRE",
                "Nadie vio un tigre... hasta que tres voces lo señalaron. Toda difamación tiene precio.",
                (255, 80, 80),
            ),
            "defeat_timeout": (
                "DERROTA — EL SILENCIO ALIMENTÓ LA MENTIRA",
                "Se acabaron los 5 minutos y el miedo cerró el mercado.",
                (255, 140, 80),
            ),
        }
        title, lesson, color = endings[outcome]
        t_surf = self._font_big.render(title, True, color)
        l_surf = self._font.render(lesson, True, (240, 240, 245))
        sub = self._font.render("Pulsa [R] para Reiniciar | [ESC] para Salir", True, (190, 195, 210))
        self._hud_surface.blit(t_surf, ((self.width - t_surf.get_width()) // 2, cy - 60))
        self._hud_surface.blit(l_surf, ((self.width - l_surf.get_width()) // 2, cy))
        self._hud_surface.blit(sub, ((self.width - sub.get_width()) // 2, cy + 60))

    def _draw_start_overlay(self, cx: int, cy: int) -> None:
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((8, 10, 18, 225))
        self._hud_surface.blit(overlay, (0, 0))

        title = self._font_big.render("CHENGHU — Tres personas hacen un tigre", True, (255, 210, 100))
        self._hud_surface.blit(title, ((self.width - title.get_width()) // 2, cy - 170))

        rules = [
            "Despiertas mareado afuera del mercado tras soñar que huías de un tigre.",
            "Una mentira ya empezó (1/3 voces). Tienes 5 minutos para frenarla en 3 escenas.",
            "",
            "1. Activa tu VISTA DEL MIEDO [F] para ver auras y distinguir la prueba real.",
            "2. Inspecciona la prueba real [E] antes de hablar con cada testigo [E].",
            "3. Si 3 voces creen la mentira, el Tigre simbólico se vuelve real.",
            "",
            "Controles: WASD moverse | Mouse mirar | F Vista del Miedo | E interactuar",
        ]
        y = cy - 90
        for line in rules:
            surf = self._font.render(line, True, (235, 235, 245))
            self._hud_surface.blit(surf, ((self.width - surf.get_width()) // 2, y))
            y += 30

        cta = self._font_big.render("Pulsa [ESPACIO] para despertar", True, (90, 240, 170))
        self._hud_surface.blit(cta, ((self.width - cta.get_width()) // 2, cy + 210))

    def _blit_hud_texture(self) -> None:
        raw = pygame.image.tobytes(self._hud_surface, "RGBA", True)
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_FOG)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self._hud_tex)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(
            GL_TEXTURE_2D, 0, GL_RGBA, self.width, self.height, 0, GL_RGBA, GL_UNSIGNED_BYTE, raw
        )

        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, self.width, 0, self.height, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        glColor4f(1.0, 1.0, 1.0, 1.0)
        glBegin(GL_QUADS)
        glTexCoord2f(0.0, 0.0); glVertex2f(0, 0)
        glTexCoord2f(1.0, 0.0); glVertex2f(self.width, 0)
        glTexCoord2f(1.0, 1.0); glVertex2f(self.width, self.height)
        glTexCoord2f(0.0, 1.0); glVertex2f(0, self.height)
        glEnd()

        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_BLEND)
        glEnable(GL_FOG)
        glEnable(GL_DEPTH_TEST)

    def close(self) -> None:
        pygame.quit()
