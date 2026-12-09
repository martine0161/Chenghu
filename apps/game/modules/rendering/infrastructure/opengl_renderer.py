"""PyGame-ce + PyOpenGL 3D Story Mode renderer with Awakening, Fear Vision, and 4 Endings."""

from __future__ import annotations

import math

import pygame
from OpenGL.GL import (
    GL_BLEND,
    GL_COLOR_BUFFER_BIT,
    GL_DEPTH_BUFFER_BIT,
    GL_DEPTH_TEST,
    GL_EXP2,
    GL_FOG,
    GL_FOG_COLOR,
    GL_FOG_DENSITY,
    GL_FOG_MODE,
    GL_LINEAR,
    GL_LINES,
    GL_MODELVIEW,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_PROJECTION,
    GL_QUADS,
    GL_RGBA,
    GL_SRC_ALPHA,
    GL_TEXTURE_2D,
    GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER,
    GL_UNSIGNED_BYTE,
    glBegin,
    glBindTexture,
    glBlendFunc,
    glClear,
    glClearColor,
    glColor3f,
    glColor4f,
    glDisable,
    glEnable,
    glEnd,
    glFogf,
    glFogfv,
    glFogi,
    glGenTextures,
    glLoadIdentity,
    glMatrixMode,
    glOrtho,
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

STATE_COLORS: dict[str, tuple[float, float, float]] = {
    "pending": (0.95, 0.65, 0.15),
    "clue_found": (0.95, 0.95, 0.45),
    "debunked": (0.20, 0.85, 0.95),
    "panicked": (0.95, 0.15, 0.15),
}

AURA_COLORS: dict[str, tuple[float, float, float, float]] = {
    "prejudice": (0.95, 0.85, 0.15, 0.35),     # Amarilla: sospecha
    "gossip": (0.95, 0.20, 0.20, 0.35),        # Roja: pánico
    "condemnation": (0.70, 0.25, 0.95, 0.35),  # Violeta: presión social
}


class OpenGLStoryRenderer:
    """Renders Story Mode 3D street, Fear Vision auras, 3-stage Tiger, and 4 endings."""

    def __init__(self, width: int = 1280, height: int = 720) -> None:
        self.width = width
        self.height = height
        pygame.init()
        pygame.display.set_mode((width, height), pygame.DOUBLEBUF | pygame.OPENGL)
        pygame.display.set_caption("CHENGHU — Tres personas hacen un tigre")
        pygame.event.set_grab(True)
        pygame.mouse.set_visible(False)

        self._font_sm = pygame.font.SysFont("consolas", 15)
        self._font = pygame.font.SysFont("consolas", 19, bold=True)
        self._font_big = pygame.font.SysFont("consolas", 34, bold=True)
        self._hud_surface = pygame.Surface((width, height), pygame.SRCALPHA)
        self._hud_tex = glGenTextures(1)

        glViewport(0, 0, width, height)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_FOG)
        glFogi(GL_FOG_MODE, GL_EXP2)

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

        self._draw_street_and_walls(walls)
        self._draw_gate(gate_pos)

        # Friend NPC at market entrance
        self._draw_humanoid(friend_pos[0], friend_pos[2], (0.25, 0.78, 0.65), fear_vision, (0.2, 0.7, 1.0, 0.3))

        ticks = pygame.time.get_ticks()
        for sector_id, lantern, clue, decoy, witness in layouts:
            state = sector_states.get(sector_id, "pending")
            color = STATE_COLORS.get(state, (1.0, 1.0, 1.0))
            self._draw_box(lantern[0], 3.8, lantern[2], 0.4, 7.6, 0.4, color)
            self._draw_box(lantern[0], 7.8, lantern[2], 1.1, 0.7, 1.1, color)

            if state == "pending":
                bob = 0.85 + 0.15 * math.sin(ticks * 0.005)
                clue_color = (0.2, 1.0, 0.9) if fear_vision else (1.0, 0.85, 0.18)
                self._draw_box(clue[0], bob, clue[2], 0.75, 0.75, 0.75, clue_color)
                self._draw_box(decoy[0], bob, decoy[2], 0.6, 0.6, 0.6, (0.68, 0.70, 0.74))

            aura = AURA_COLORS.get(sector_id, (1.0, 0.3, 0.3, 0.3))
            if state == "debunked":
                aura = (0.2, 0.85, 0.95, 0.2)
            self._draw_humanoid(witness[0], witness[2], color, fear_vision, aura)

        self._draw_tiger_stage(tiger_stage, tiger_pos, player_pos, ticks)

        self._draw_hud(
            started=started,
            fear_vision=fear_vision,
            belief_voices=belief_voices,
            remaining_sec=remaining_sec,
            climax_remaining_sec=climax_remaining_sec,
            debunked_count=debunked_count,
            total_sectors=total_sectors,
            outcome=outcome,
            prompt_lines=prompt_lines,
        )
        pygame.display.flip()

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
        glColor3f(0.13, 0.13, 0.17)
        glBegin(GL_QUADS)
        glVertex3f(-10.0, 0.0, -28.0)
        glVertex3f(10.0, 0.0, -28.0)
        glVertex3f(10.0, 0.0, 26.0)
        glVertex3f(-10.0, 0.0, 26.0)
        glEnd()

        glColor3f(0.21, 0.21, 0.27)
        glBegin(GL_LINES)
        for i in range(-10, 11, 2):
            glVertex3f(float(i), 0.01, -28.0)
            glVertex3f(float(i), 0.01, 26.0)
        for j in range(-28, 27, 2):
            glVertex3f(-10.0, 0.01, float(j))
            glVertex3f(10.0, 0.01, float(j))
        glEnd()

        wall_color = (0.17, 0.16, 0.20)
        self._draw_box(0.0, 2.0, -27.5, 20.0, 4.0, 1.0, wall_color)
        self._draw_box(-9.5, 2.0, -1.0, 1.0, 4.0, 54.0, wall_color)
        self._draw_box(9.5, 2.0, -1.0, 1.0, 4.0, 54.0, wall_color)

        stall_color = (0.25, 0.19, 0.16)
        for cx, cz, sx, sz, h in walls:
            self._draw_box(cx, h * 0.5, cz, sx, h, sz, stall_color)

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
            # Torso + dark stripes
            self._draw_box(0.0, 1.15, 0.0, 1.3, 1.0, 2.4, body_col)
            self._draw_box(0.0, 1.18, -0.5, 1.34, 1.04, 0.25, stripe_col)
            self._draw_box(0.0, 1.18, 0.3, 1.34, 1.04, 0.25, stripe_col)
            # Head, ears, snout & glowing eyes
            self._draw_box(0.0, 1.6, 1.45, 0.95, 0.85, 0.85, body_col)
            self._draw_box(-0.32, 2.1, 1.35, 0.22, 0.25, 0.18, stripe_col)
            self._draw_box(0.32, 2.1, 1.35, 0.22, 0.25, 0.18, stripe_col)
            self._draw_box(0.0, 1.45, 1.95, 0.55, 0.4, 0.35, (0.95, 0.65, 0.45))
            self._draw_box(-0.26, 1.72, 1.88, 0.2, 0.16, 0.08, (1.0, 0.95, 0.2))
            self._draw_box(0.26, 1.72, 1.88, 0.2, 0.16, 0.08, (1.0, 0.95, 0.2))
            # Four legs & tail
            for lx in (-0.45, 0.45):
                for lz in (-0.85, 0.85):
                    self._draw_box(lx, 0.45, lz, 0.32, 0.9, 0.32, body_col)
            self._draw_box(0.0, 1.35, -1.65, 0.2, 0.2, 1.1, stripe_col)

        glPopMatrix()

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
    ) -> None:
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        glPushMatrix()
        glTranslatef(cx, cy, cz)
        glColor4f(*rgba)
        glBegin(GL_QUADS)
        glVertex3f(-hx, -hy, hz); glVertex3f(hx, -hy, hz); glVertex3f(hx, hy, hz); glVertex3f(-hx, hy, hz)
        glVertex3f(-hx, -hy, -hz); glVertex3f(-hx, hy, -hz); glVertex3f(hx, hy, -hz); glVertex3f(hx, -hy, -hz)
        glVertex3f(-hx, -hy, -hz); glVertex3f(-hx, -hy, hz); glVertex3f(-hx, hy, hz); glVertex3f(-hx, hy, -hz)
        glVertex3f(hx, -hy, -hz); glVertex3f(hx, hy, -hz); glVertex3f(hx, hy, hz); glVertex3f(hx, -hy, hz)
        glVertex3f(-hx, hy, -hz); glVertex3f(-hx, hy, hz); glVertex3f(hx, hy, hz); glVertex3f(hx, hy, -hz)
        glVertex3f(-hx, -hy, -hz); glVertex3f(hx, -hy, -hz); glVertex3f(hx, -hy, hz); glVertex3f(-hx, -hy, hz)
        glEnd()
        glPopMatrix()

    def _draw_hud(
        self,
        *,
        started: bool,
        fear_vision: bool,
        belief_voices: int,
        remaining_sec: float,
        climax_remaining_sec: float,
        debunked_count: int,
        total_sectors: int,
        outcome: str,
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

        controls = "WASD Mover | F Vista Miedo | E Usar | R Reiniciar"
        c_surf = self._font_sm.render(controls, True, (180, 185, 200))
        self._hud_surface.blit(c_surf, (self.width - c_surf.get_width() - 18, 15))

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
        raw = pygame.image.tostring(self._hud_surface, "RGBA", True)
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
