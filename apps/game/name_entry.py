"""The name the player types on the title screen, and where results are sent."""

from __future__ import annotations

from collections.abc import Mapping
from enum import Enum, auto

import pygame

MAX_NAME = 20
ANONYMOUS = "Anónimo"
ONLINE_URL = "https://chenghu.m6dreamer.com"


class TitleAction(Enum):
    START = auto()
    QUIT = auto()


class NameEntry:
    """Every letter belongs to the name here, so Q and R do not act as shortcuts."""

    def __init__(self) -> None:
        self.name = ""

    @property
    def alias(self) -> str:
        return self.name.strip() or ANONYMOUS

    def handle(self, event: pygame.event.Event) -> TitleAction | None:
        if event.type == pygame.TEXTINPUT:
            typed = "".join(char for char in event.text if char.isprintable())
            self.name = (self.name + typed).lstrip()[:MAX_NAME]
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE:
                self.name = self.name[:-1]
            elif event.key == pygame.K_ESCAPE:
                return TitleAction.QUIT
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) or (
                event.key == pygame.K_SPACE and not self.name
            ):
                return TitleAction.START
        return None


def api_url(env: Mapping[str, str], *, frozen: bool) -> str | None:
    """The downloaded game uploads results; running from source does so only on request."""
    if "CHENGHU_API_URL" in env:
        return env["CHENGHU_API_URL"] or None
    return ONLINE_URL if frozen else None
