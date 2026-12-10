"""Each proof has a drawing the player can recognise."""

import pygame
from modules.rendering.infrastructure.clue_art import clue_picture


def test_every_proof_has_its_own_drawing() -> None:
    pictures = [clue_picture(s) for s in ("prejudice", "gossip", "condemnation")]

    raw = {pygame.image.tobytes(p, "RGB") for p in pictures}
    assert len(raw) == 3
    for picture in pictures:
        colours = {
            tuple(picture.get_at((x, y)))
            for x in range(0, picture.get_width(), 9)
            for y in range(0, picture.get_height(), 9)
        }
        assert len(colours) >= 4
