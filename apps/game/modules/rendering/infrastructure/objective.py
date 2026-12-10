"""What the player should do next, for the arrow and the highlighted scene."""

from __future__ import annotations


def next_objective(order: list[str], states: dict[str, str]) -> tuple[str, str] | None:
    """The sector to go to and what to look for there: its "witness" or its "clue".

    A proof already in hand wins over the story order.
    """
    for wanted, target in (("clue_found", "witness"), ("pending", "clue")):
        for sector_id in order:
            if states.get(sector_id, "pending") == wanted:
                return sector_id, target
    return None
