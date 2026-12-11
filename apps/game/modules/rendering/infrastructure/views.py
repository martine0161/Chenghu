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
class ViewpointView:
    """Where to stand (x, z) and what to look at, for one proof to make sense."""

    sector_id: str
    spot: tuple[float, float]
    target: tuple[float, float, float]
    # The real object the picture is drawn around.
    clue: tuple[float, float]


@dataclass(frozen=True)
class HuntView:
    sector_id: str
    match: float
    hold: float
    hint: bool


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
    solved: tuple[str, ...] = ()
    viewpoints: tuple[ViewpointView, ...] = ()
    hunt: HuntView | None = None
    # (sector, how far the tiger has turned into the truth)
    reveal: tuple[str, float] | None = None
    stamina: float = 1.0
    exhausted: bool = False
    pouncing: bool = False
    gate_opens_in: float = 0.0
    chase_time_left: float = 0.0
    escape_wins: bool = True
    clue_card: str | None = None
    # (x, z, strength) the floor trail leads to
    trail: tuple[float, float, float] | None = None
    # (x, z, whether the player already has the proof) of the witness to talk to
    marker: tuple[float, float, bool] | None = None
    clue_card_text: str = ""
    # What the player has typed on the title screen
    player_name: str = ""
