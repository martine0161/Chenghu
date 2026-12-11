"""Plain data the renderer needs from the outside world."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TownspersonView:
    x: float
    z: float
    heading: float
    walk: float
    phase: float
    gesture: float
    variant: int
    speech: str | None = None


@dataclass(frozen=True)
class DialogueView:
    speaker: str
    step: int
    step_label: str
    witness_line: str
    options: tuple[str, ...]
    reaction: str
    time_left: float
    clue: str = ""
    hint: str = ""


@dataclass(frozen=True)
class HudView:
    """Everything the overlay needs beyond the 3D scene."""

    dialogue: DialogueView | None = None
    flash_kind: str | None = None
    flash_strength: float = 0.0
    ending_lines: tuple[str, ...] = ()
    ending_story: str = ""
    escaped: bool = False
    heard: tuple[str, ...] = ()
    viewed: tuple[str, ...] = ()
    # (sector, x, z) of the spot each witness looked from.
    viewpoints: tuple[tuple[str, float, float], ...] = ()
    stamina: float = 1.0
    exhausted: bool = False
    pouncing: bool = False
    gate_opens_in: float = 0.0
    chase_time_left: float = 0.0
    escape_wins: bool = True
    clue_card: str | None = None
    clue_card_text: str = ""
