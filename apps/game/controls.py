"""Pure routing of keys and window events, so an accident cannot ruin a match."""

from __future__ import annotations

from enum import Enum, auto

import pygame


class KeyAction(Enum):
    QUIT = auto()
    PAUSE = auto()
    RESUME = auto()
    RESTART = auto()


ANSWER_KEYS = {
    pygame.K_1: 1,
    pygame.K_2: 2,
    pygame.K_3: 3,
    pygame.K_KP1: 1,
    pygame.K_KP2: 2,
    pygame.K_KP3: 3,
}


def answer_for_key(key: int) -> int | None:
    """The interrogation option a key picks, from either row of numbers."""
    return ANSWER_KEYS.get(key)


def should_pause_on_focus_loss(event_type: int, *, playing: bool, paused: bool) -> bool:
    """Switching windows must not let the clock run out."""
    return event_type == pygame.WINDOWFOCUSLOST and playing and not paused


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
