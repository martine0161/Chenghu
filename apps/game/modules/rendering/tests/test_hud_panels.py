import pygame
from modules.rendering.infrastructure.hud_panels import Fonts, draw_flash


def _make_fonts() -> Fonts:
    pygame.font.init()
    font = pygame.font.Font(None, 24)
    return Fonts(xs=font, sm=font, md=font, lg=font)


def test_draw_flash_supports_all_known_and_unknown_kinds() -> None:
    pygame.init()
    surface = pygame.Surface((640, 360), pygame.SRCALPHA)
    fonts = _make_fonts()

    for kind in ("calm", "warning", "error", "tiger", "screamer", "unknown_kind"):
        surface.fill((0, 0, 0, 0))
        draw_flash(surface, fonts, kind, 0.8)
        # Every flash kind should draw a visible veil onto the surface without raising.
        assert surface.get_at((10, 10)).a > 0
