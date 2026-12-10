"""Text helpers for the HUD."""

from __future__ import annotations

import pygame


def fit_text(
    font: pygame.font.Font, text: str, color: tuple[int, int, int], max_width: int
) -> pygame.Surface:
    """Render ``text``, scaling it down when it would be wider than ``max_width``."""
    surface = font.render(text, True, color)
    width, height = surface.get_size()
    max_width = max(1, max_width)
    if width <= max_width:
        return surface
    scaled_height = max(1, round(height * max_width / width))
    return pygame.transform.smoothscale(surface, (max_width, scaled_height))
