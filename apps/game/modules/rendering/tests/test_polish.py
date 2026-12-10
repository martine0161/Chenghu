"""Small things the fourth jury round could see from the audience."""

import pygame
import pytest
from modules.rendering.infrastructure.costumes import COSTUMES
from modules.rendering.infrastructure.hud_panels import Fonts, answer_hint, draw_chase
from modules.rendering.infrastructure.moderngl_renderer import SHADOW_SIZE, shadow_matrix
from modules.rendering.infrastructure.views import HudView
from pyglm import glm


@pytest.mark.parametrize("sector_id", ["prejudice", "gossip", "condemnation"])
def test_dyed_robes_stop_at_the_wrists(sector_id: str) -> None:
    # Both meshes hold their arms out: anything this far from the body is a hand.
    assert 0.4 <= COSTUMES[sector_id].wrist <= 0.65


@pytest.mark.parametrize(
    ("options", "hint"),
    [
        (3, "Responde con las teclas 1, 2 o 3"),
        (2, "Responde con las teclas 1 o 2"),
        (1, "Responde con la tecla 1"),
    ],
)
def test_the_hint_names_only_the_keys_that_answer(options: int, hint: str) -> None:
    assert answer_hint(options) == hint


def test_the_chase_messages_sit_on_a_dark_panel() -> None:
    pygame.font.init()
    font = pygame.font.Font(None, 28)
    screen = pygame.Surface((1280, 720), pygame.SRCALPHA)
    screen.fill((110, 245, 180))  # the worst case: the green gate behind green text

    draw_chase(screen, Fonts(font, font, font, font), HudView())

    behind_the_text = screen.get_at((340, 145))
    assert max(behind_the_text[:3]) < 80


@pytest.mark.parametrize("step", [0.013, 0.37, 1.6])
def test_walking_moves_the_shadow_grid_by_whole_texels(step: float) -> None:
    point = glm.vec4(2.0, 0.0, -3.0, 1.0)
    before = shadow_matrix(4.0) * point
    after = shadow_matrix(4.0 - step) * point

    for axis in (0, 1):
        texels = (after[axis] - before[axis]) * SHADOW_SIZE / 2
        assert texels == pytest.approx(round(texels), abs=0.02)
