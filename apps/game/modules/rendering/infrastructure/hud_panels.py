"""2D panels of the HUD: rules card, interrogation, chase and event flashes."""

from __future__ import annotations

from dataclasses import dataclass

import pygame

from .text import fit_text, wrap_text
from .views import DialogueView, HudView

GOLD = (255, 210, 110)
WHITE = (243, 240, 232)
MUTED = (188, 193, 212)
GREEN = (110, 245, 180)
RED = (255, 105, 95)

# Each new believer is the proverb happening in front of the player.
FLASH_TEXT = {
    "calm": "¡RUMOR CALMADO!",
    "won": "¡GANASTE! Desmentiste a los tres testigos",
    "warning": "¡Cuidado! La gente empieza a murmurar",
    "error": "Ahora DOS personas aseguran que hay un tigre",
    "tiger": "TRES personas lo aseguran: ¡EL TIGRE ES REAL!",
    "screamer": "¡EL TIGRE TE ALCANZÓ!",
}

PROVERB = "Si una persona dice que hay un tigre, no le crees. Si lo dicen tres, sí."

RULES: tuple[tuple[str, tuple[str, ...], tuple[int, int, int]], ...] = (
    (
        "LA HISTORIA",
        (
            "En el mercado corre un rumor: «hay un tigre». Nadie lo ha visto.",
            PROVERB,
            "Aquí, además, se vuelve real.",
        ),
        GOLD,
    ),
    (
        "TU MISIÓN",
        (
            "Desmiente a 3 testigos antes de 5 minutos. Con cada uno:",
            "Escúchalo y examina su prueba (con F brilla).",
            "Busca el ángulo donde los pedazos encajan, y respóndele (1, 2, 3).",
        ),
        GOLD,
    ),
    ("GANAS", ("si desmientes a los 3, o si escapas después de desmentir al menos a 1.",), GREEN),
    (
        "PIERDES",
        (
            "si se acaba el tiempo, o si el rumor crece tanto que te alcanza.",
            "Si fallas, callas o pasas 3 minutos sin avanzar, convences a otra persona.",
            "Tu primer error es un aviso; luego cada testigo convence a 1. Con 3, hay tigre.",
        ),
        RED,
    ),
)


_ENDINGS = {
    "victory_full": (
        "VICTORIA PLENA — LA VERDAD DISIPÓ EL MIEDO",
        "La mentira muere cuando alguien mira los hechos. No dejaste que tuviera cuerpo.",
        (90, 245, 175),
    ),
    "victory_bitter": (
        "VICTORIA AMARGA — FRENASTE AL TIGRE, PERO QUEDÓ DUDA",
        "Evitaste la tragedia a tiempo, pero una mentira ya echó raíz en el mercado.",
        (255, 215, 105),
    ),
    "defeat_caught": (
        "DERROTA — TRES PERSONAS HICIERON AL TIGRE",
        "Nadie vio un tigre... hasta que tres voces lo señalaron. Toda difamación tiene precio.",
        (255, 85, 85),
    ),
    "defeat_timeout": (
        "DERROTA — EL SILENCIO ALIMENTÓ LA MENTIRA",
        "Se acabaron los 5 minutos y el miedo cerró el mercado.",
        (255, 145, 85),
    ),
}


def ending_copy(outcome: str, voices: int) -> tuple[str, str, tuple[int, int, int]]:
    """Title, lesson and colour of an ending."""
    if outcome == "victory_bitter" and voices >= 3:
        # The player got away from a tiger that did become real.
        return (
            "VICTORIA AMARGA — ESCAPASTE, PERO EL RUMOR SIGUE VIVO",
            "Tres personas lo creyeron y el tigre existió. Te salvó la verdad que sí mostraste.",
            _ENDINGS[outcome][2],
        )
    return _ENDINGS[outcome]


@dataclass(frozen=True)
class Fonts:
    xs: pygame.font.Font
    sm: pygame.font.Font
    md: pygame.font.Font
    lg: pygame.font.Font


def _box(
    target: pygame.Surface,
    rect: pygame.Rect,
    fill: tuple[int, int, int, int],
    border: tuple[int, int, int] | None = None,
    width: int = 2,
) -> None:
    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(panel, fill, panel.get_rect(), border_radius=12)
    if border is not None:
        pygame.draw.rect(panel, (*border, 215), panel.get_rect(), width, border_radius=12)
    target.blit(panel, rect.topleft)


def _centered(target: pygame.Surface, surface: pygame.Surface, y: int) -> None:
    target.blit(surface, ((target.get_width() - surface.get_width()) // 2, y))


def draw_rules_card(target: pygame.Surface, fonts: Fonts, top: int) -> int:
    """Draw story, mission and win/lose rules. Return the y below the card."""
    width = min(860, target.get_width() - 60)
    height = 24 + sum(len(lines) * 27 + 10 for _, lines, _ in RULES)
    x = (target.get_width() - width) // 2
    _box(target, pygame.Rect(x, top, width, height), (12, 14, 24, 228), (220, 175, 90))
    y = top + 14
    for heading, lines, color in RULES:
        target.blit(fonts.sm.render(heading, True, color), (x + 24, y + 1))
        for line in lines:
            target.blit(fit_text(fonts.sm, line, WHITE, width - 190), (x + 160, y + 1))
            y += 27
        y += 10
    return top + height


def draw_interrogation(
    target: pygame.Surface,
    fonts: Fonts,
    dialogue: DialogueView,
    portrait: pygame.Surface | None,
    accent: tuple[int, int, int],
) -> None:
    width = target.get_width() - 100
    height = 372
    x, y = 50, target.get_height() - height - 18
    _box(target, pygame.Rect(x, y, width, height), (10, 12, 22, 236), accent)
    text_x = x + 22
    if portrait is not None:
        target.blit(portrait, (x + 18, y + 18))
        pygame.draw.rect(target, accent, (x + 18, y + 18, 170, 170), 2, border_radius=8)
        text_x = x + 208
    room = x + width - text_x - 22

    header = f"{dialogue.speaker.upper()}   ·   Pregunta {dialogue.step + 1} de 2: {dialogue.step_label}"
    target.blit(fit_text(fonts.sm, header, accent, room), (text_x, y + 16))
    line_y = y + 46
    # After a wrong answer the witness reacts; that reaction replaces the old line.
    spoken, color = (
        (dialogue.reaction, RED) if dialogue.reaction else (dialogue.witness_line, WHITE)
    )
    for part in wrap_text(fonts.md, f"«{spoken}»", room)[:2]:
        target.blit(fonts.md.render(part, True, color), (text_x, line_y))
        line_y += 28

    if dialogue.clue:
        for row, part in enumerate(wrap_text(fonts.xs, f"Tu prueba: {dialogue.clue}", room)[:2]):
            target.blit(fonts.xs.render(part, True, GREEN), (text_x, y + 106 + row * 21))

    option_y = y + 154
    for number, option in enumerate(dialogue.options, start=1):
        rect = pygame.Rect(text_x, option_y, room, 46)
        # Every answer looks the same on purpose.
        _box(target, rect, (38, 36, 58, 232), (228, 196, 128))
        label = fit_text(fonts.sm, f"[{number}]  {option}", WHITE, room - 30)
        target.blit(label, (rect.x + 16, rect.y + (46 - label.get_height()) // 2))
        option_y += 54

    if dialogue.hint:
        text = f"{dialogue.hint}   ({answer_hint(len(dialogue.options))})"
        target.blit(fit_text(fonts.xs, text, GOLD, room), (text_x, y + height - 54))
    else:
        keys = fonts.xs.render(answer_hint(len(dialogue.options)), True, MUTED)
        target.blit(keys, (text_x, y + height - 54))

    bar = pygame.Rect(text_x, y + height - 24, room, 10)
    pygame.draw.rect(target, (60, 62, 82), bar, border_radius=5)
    fill = bar.copy()
    fill.width = max(1, int(bar.width * dialogue.time_left))
    pygame.draw.rect(target, GOLD if dialogue.time_left > 0.33 else RED, fill, border_radius=5)


def answer_hint(options: int) -> str:
    """Which keys answer right now: wrong options disappear from the list."""
    keys = [str(number) for number in range(1, options + 1)]
    if len(keys) == 1:
        return f"Responde con la tecla {keys[0]}"
    return f"Responde con las teclas {', '.join(keys[:-1])} o {keys[-1]}"


def draw_chase(target: pygame.Surface, fonts: Fonts, hud: HudView) -> None:
    width, height = target.get_size()
    # The green gate is right behind these lines: they need their own background.
    backdrop = pygame.Rect(width // 2 - 330, 88, 660, 84 if hud.escape_wins else 118)
    _box(target, backdrop, (10, 12, 22, 225))
    _centered(target, fit_text(fonts.lg, "¡CORRE AL PORTÓN VERDE!", RED, width - 60), 94)
    gate = (
        f"El portón se abre en {hud.gate_opens_in:.0f} s: ¡aguanta!"
        if hud.gate_opens_in > 0.5
        else f"¡EL PORTÓN ESTÁ ABIERTO! Te quedan {hud.chase_time_left:.0f} s"
    )
    _centered(target, fonts.md.render(gate, True, GREEN), 142)
    if not hud.escape_wins:
        warning = "No desmentiste a nadie: aunque escapes, la mentira gana."
        _centered(target, fonts.sm.render(warning, True, GOLD), 176)

    _box(target, pygame.Rect(width // 2 - 280, height - 118, 560, 94), (10, 12, 22, 220), RED)
    keys = "Shift: correr   ·   A / D: esquivar el zarpazo"
    _centered(target, fonts.sm.render(keys, True, WHITE), height - 106)
    bar = pygame.Rect(width // 2 - 240, height - 70, 480, 16)
    pygame.draw.rect(target, (60, 62, 82), bar, border_radius=8)
    fill = bar.copy()
    fill.width = max(1, int(bar.width * hud.stamina))
    pygame.draw.rect(target, RED if hud.exhausted else GREEN, fill, border_radius=8)
    label = "SIN ALIENTO" if hud.exhausted else "ENERGÍA"
    _centered(target, fonts.xs.render(label, True, MUTED), height - 50)

    if hud.pouncing:
        pygame.draw.rect(target, (*RED, 235), target.get_rect(), 16)
        _box(target, pygame.Rect(width // 2 - 240, height // 2 - 38, 480, 76), (120, 12, 12, 235), GOLD, 3)
        _centered(target, fonts.lg.render("« A    ¡ESQUIVA!    D »", True, WHITE), height // 2 - 23)


def draw_flash(
    target: pygame.Surface, fonts: Fonts, kind: str, strength: float, left: int = 0
) -> None:
    """A short full-screen reaction. It says who believes, never what comes next."""
    calm = kind in ("calm", "won")
    color = {"won": (40, 190, 130), "calm": (40, 190, 130), "warning": (200, 120, 10), "error": (190, 20, 20), "tiger": (210, 10, 10), "screamer": (235, 18, 18)}[kind]
    veil = pygame.Surface(target.get_size(), pygame.SRCALPHA)
    veil.fill((*color, int((60 if calm else 130) * strength)))
    target.blit(veil, (0, 0))
    words = FLASH_TEXT[kind]
    if kind == "calm" and left:
        words += f" Falta{'n' if left > 1 else ''} {left}"
    title = fit_text(fonts.lg, words, WHITE, target.get_width() - 80)
    alpha = int(255 * min(1.0, strength * 2))
    y = target.get_height() // 2 - 110
    band = pygame.Rect(0, y - 14, target.get_width(), title.get_height() + 28)
    _box(target, band, (10, 8, 14, alpha * 3 // 4))
    title.set_alpha(alpha)
    _centered(target, title, y)


def draw_angle_meter(
    surface: pygame.Surface, font: pygame.font.Font, match: float, hold: float
) -> None:
    """How close the player is to the angle where the pieces fit."""
    width, height = 340, 16
    x = (surface.get_width() - width) // 2
    # Under the objective line, so it never covers the ground.
    y = 128
    locked = match >= 1.0
    colour = GREEN if locked else GOLD
    label = "¡Ahí! Quédate quieto..." if locked else f"ENCAJE {int(match * 100)} %"
    text = font.render(label, True, colour)
    back = pygame.Surface((width + 32, height + text.get_height() + 22), pygame.SRCALPHA)
    pygame.draw.rect(back, (10, 12, 22, 215), back.get_rect(), border_radius=12)
    surface.blit(back, (x - 16, y - text.get_height() - 12))
    surface.blit(text, ((surface.get_width() - text.get_width()) // 2, y - text.get_height() - 6))
    pygame.draw.rect(surface, (60, 62, 78), (x, y, width, height), border_radius=8)
    filled = int(width * (hold if locked else match))
    if filled > 0:
        pygame.draw.rect(surface, colour, (x, y, filled, height), border_radius=8)
