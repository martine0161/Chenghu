"""Pure routing of the system keys, so a stray key cannot ruin a match."""

from __future__ import annotations

from enum import Enum, auto

import pygame


class KeyAction(Enum):
    QUIT = auto()
    PAUSE = auto()
    RESUME = auto()
    RESTART = auto()


def route_key(key: int, *, started: bool, playing: bool, paused: bool) -> KeyAction | None:
    """Return the system action for a key, or None when it must be ignored here.

    `playing` means a match is under way (started and without an ending).
    """
    if key == pygame.K_ESCAPE and playing:
        return KeyAction.RESUME if paused else KeyAction.PAUSE
    if key == pygame.K_q and (paused or not playing):
        return KeyAction.QUIT
    if key == pygame.K_r and started and (paused or not playing):
        return KeyAction.RESTART
    return None
