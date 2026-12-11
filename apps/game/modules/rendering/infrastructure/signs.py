"""Wooden signboards that name each place, so directions can be followed."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import pygame

from .scenery import GARLAND_ROWS
from .text import fit_text

BOARD_WIDTH = 3.0
BOARD_HEIGHT = 0.7
BOARD_BOTTOM = 3.0
# A garland pole this close in depth would pierce the board.
POLE_CLEARANCE = 0.4
# The post stands this far from the middle of the board, on the house side.
POST_OFFSET = 1.65


@dataclass(frozen=True)
class Sign:
    text: str
    x: float
    z: float
    bottom: float = BOARD_BOTTOM

    @property
    def post_x(self) -> float:
        return self.x + (POST_OFFSET if self.x > 0 else -POST_OFFSET)


def place_signs(
    witnesses: Sequence[tuple[str, tuple[float, float]]], names: Mapping[str, str]
) -> list[Sign]:
    """One sign over each witness, a little behind them as seen from the entrance."""
    return [
        Sign(names[sector_id], x - (0.4 if x > 0 else -0.4), _clear_of_poles(z - 0.5))
        for sector_id, (x, z) in witnesses
        if sector_id in names
    ]


def _clear_of_poles(z: float) -> float:
    """Step further back when a row of poles runs through that depth."""
    for row in GARLAND_ROWS:
        if abs(z - row) < POLE_CLEARANCE:
            return row - 2 * POLE_CLEARANCE
    return z


def paint_sign(text: str, font: pygame.font.Font) -> pygame.Surface:
    """Gold lettering on red lacquer."""
    size = (600, int(600 * BOARD_HEIGHT / BOARD_WIDTH))
    board = pygame.Surface(size, pygame.SRCALPHA)
    board.fill((112, 22, 16))
    pygame.draw.rect(board, (232, 180, 70), board.get_rect().inflate(-16, -16), 6)
    title = fit_text(font, text, (255, 224, 150), size[0] - 60)
    board.blit(title, title.get_rect(center=board.get_rect().center))
    return board
