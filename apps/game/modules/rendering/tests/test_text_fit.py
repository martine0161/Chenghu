"""Long Spanish copy must never run off the screen."""

import pygame
from modules.rendering.infrastructure.text import fit_text


def test_fit_text_shrinks_only_what_does_not_fit() -> None:
    pygame.font.init()
    font = pygame.font.SysFont("georgia,serif", 38, bold=True)
    long_title = "VICTORIA AMARGA — FRENASTE AL TIGRE, PERO QUEDÓ DUDA"

    fitted = fit_text(font, long_title, (255, 255, 255), 600)
    short = fit_text(font, "PAUSA", (255, 255, 255), 600)

    assert fitted.get_width() <= 600
    assert fitted.get_height() > 0
    assert short.get_width() == font.size("PAUSA")[0]
