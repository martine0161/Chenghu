"""Drawings of the three proofs. The props in the street are too crude to read."""

from __future__ import annotations

import math

import pygame

from .text import wrap_text

SIZE = (480, 230)
INK = (24, 16, 14)
ORANGE = (236, 128, 24)
WOOD = (104, 66, 38)
SKIN = (226, 176, 132)
BONE = (236, 228, 204)


def _silk(s: pygame.Surface) -> None:
    """A strip of dyed cloth on a nail, and the fingers it stained."""
    s.fill((176, 148, 112))
    pygame.draw.rect(s, WOOD, (92, 0, 66, 230))
    for y in (46, 120, 196):
        pygame.draw.line(s, (78, 48, 28), (96, y), (154, y + 6), 3)
    cloth = [(118, 40), (196, 52), (214, 120), (196, 188), (216, 214), (182, 204),
             (170, 224), (154, 202), (126, 218), (134, 150), (112, 96)]
    pygame.draw.polygon(s, ORANGE, cloth)
    for top in (76, 114, 152, 188):
        pygame.draw.polygon(
            s, INK, [(124, top), (160, top + 10), (202, top - 2), (200, top + 12), (160, top + 24), (130, top + 12)]
        )
    pygame.draw.circle(s, (70, 74, 82), (128, 42), 10)
    pygame.draw.circle(s, (170, 176, 186), (125, 39), 4)
    # Drops of fresh dye, and a hand that touched it.
    for x, y in ((226, 150), (236, 188), (220, 210)):
        pygame.draw.circle(s, ORANGE, (x, y), 6)
        pygame.draw.polygon(s, ORANGE, [(x - 5, y - 2), (x, y - 16), (x + 5, y - 2)])
    pygame.draw.ellipse(s, SKIN, (330, 112, 110, 100))
    for i, x in enumerate((322, 350, 380, 410)):
        top = 52 + abs(i - 1) * 12
        pygame.draw.rect(s, SKIN, (x, top, 24, 100), border_radius=12)
        pygame.draw.ellipse(s, ORANGE, (x + 1, top, 22, 30))
    pygame.draw.circle(s, ORANGE, (372, 160), 13)


def _paw(s: pygame.Surface, x: int, y: int) -> None:
    """A dog's print: four toes, each with its claw showing."""
    dirt = (58, 36, 24)
    pygame.draw.ellipse(s, dirt, (x - 22, y, 44, 34))
    for dx, dy in ((-27, -12), (-10, -27), (10, -27), (27, -12)):
        pygame.draw.ellipse(s, dirt, (x + dx - 8, y + dy - 6, 16, 20))
        tip = (x + dx * 1.35, y + dy - 25)
        pygame.draw.polygon(s, INK, [(x + dx - 4, y + dy - 10), tip, (x + dx + 4, y + dy - 10)])


def _tracks(s: pygame.Surface) -> None:
    """Small prints with claws, next to a bowl of gnawed bones."""
    s.fill((164, 126, 86))
    for x, y in ((58, 178), (128, 128), (190, 184), (252, 122)):
        _paw(s, x, y)
    for (ax, ay), (bx, by) in (((322, 92), (420, 128)), ((420, 84), (338, 134))):
        pygame.draw.line(s, BONE, (ax, ay), (bx, by), 13)
        for x, y in ((ax, ay), (bx, by)):
            pygame.draw.circle(s, BONE, (x - 6, y - 5), 9)
            pygame.draw.circle(s, BONE, (x + 6, y + 5), 9)
    pygame.draw.polygon(s, (52, 84, 128), [(300, 128), (448, 128), (416, 196), (332, 196)])
    pygame.draw.ellipse(s, (90, 128, 178), (300, 117, 148, 22), 6)


def _limbs(s: pygame.Surface, base: tuple[int, int], scale: float, color, width: int) -> None:
    """Five crooked tips: the same shape for the branch and for its shadow."""
    for angle, length in ((-170, 78), (-142, 100), (-114, 108), (-86, 96), (-56, 70)):
        a = math.radians(angle)
        elbow = (base[0] + math.cos(a) * length * 0.6 * scale, base[1] + math.sin(a) * length * 0.6 * scale)
        b = math.radians(angle - 24)
        tip = (elbow[0] + math.cos(b) * length * 0.5 * scale, elbow[1] + math.sin(b) * length * 0.5 * scale)
        pygame.draw.line(s, color, base, elbow, int(width * scale))
        pygame.draw.line(s, color, elbow, tip, max(2, int(width * scale * 0.55)))
        pygame.draw.circle(s, color, elbow, int(width * scale * 0.5))


def _branch(s: pygame.Surface) -> None:
    """A pine branch in front of a lantern, throwing a giant claw on the wall."""
    s.fill((196, 152, 96))
    shadow = (66, 44, 40)
    pygame.draw.line(s, shadow, (210, 230), (170, 178), 34)
    _limbs(s, (170, 178), 1.35, shadow, 20)
    glow = pygame.Surface(SIZE, pygame.SRCALPHA)
    for radius, alpha in ((86, 40), (60, 60), (40, 90)):
        pygame.draw.circle(glow, (255, 232, 150, alpha), (420, 160), radius)
    s.blit(glow, (0, 0))
    pygame.draw.line(s, WOOD, (330, 230), (350, 168), 12)
    _limbs(s, (350, 168), 0.55, (40, 96, 52), 18)
    pygame.draw.line(s, INK, (420, 96), (420, 128), 3)
    pygame.draw.ellipse(s, (214, 52, 34), (392, 126, 56, 70))
    pygame.draw.ellipse(s, (255, 214, 110), (406, 138, 28, 46))
    for y in (124, 190):
        pygame.draw.rect(s, INK, (404, y, 32, 9))


_PICTURES = {"prejudice": _silk, "gossip": _tracks, "condemnation": _branch}


def clue_picture(sector_id: str) -> pygame.Surface:
    picture = pygame.Surface(SIZE)
    _PICTURES[sector_id](picture)
    return picture


def draw_clue_card(
    target: pygame.Surface,
    heading: pygame.font.Font,
    body: pygame.font.Font,
    sector_id: str,
    text: str,
) -> None:
    """The proof the player just picked up: its drawing and what can be seen in it."""
    lines = wrap_text(body, text, SIZE[0])
    card = pygame.Rect(0, 0, SIZE[0] + 32, SIZE[1] + 96 + len(lines) * 28)
    card.midtop = (target.get_width() // 2, 96)
    panel = pygame.Surface(card.size, pygame.SRCALPHA)
    pygame.draw.rect(panel, (10, 12, 22, 235), panel.get_rect(), border_radius=14)
    pygame.draw.rect(panel, (255, 210, 110), panel.get_rect(), 2, border_radius=14)
    target.blit(panel, card)
    title = heading.render("ENCONTRASTE UNA PRUEBA", True, (255, 210, 110))
    target.blit(title, title.get_rect(midtop=(card.centerx, card.y + 10)))
    target.blit(clue_picture(sector_id), (card.x + 16, card.y + 44))
    y = card.y + 54 + SIZE[1]
    for line in lines:
        row = body.render(line, True, (243, 240, 232))
        target.blit(row, row.get_rect(midtop=(card.centerx, y)))
        y += 28
    close = body.render("[E] Cerrar", True, (255, 210, 110))
    target.blit(close, close.get_rect(midtop=(card.centerx, y + 2)))
