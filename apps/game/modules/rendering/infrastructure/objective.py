"""What the player should do next, for the arrow and the highlighted scene."""

from __future__ import annotations


def next_objective(
    order: list[str],
    states: dict[str, str],
    heard: tuple[str, ...] = (),
    viewed: tuple[str, ...] = (),
) -> tuple[str, str] | None:
    """The sector to go to and what to do there.

    "listen" to the witness, "look" from where they stood, find the "clue", then
    go back to the "witness".
    A proof already in hand wins over the story order.
    """
    for sector_id in order:
        if states.get(sector_id, "pending") == "clue_found":
            return sector_id, "witness"
    for sector_id in order:
        if states.get(sector_id, "pending") == "pending":
            if sector_id not in heard:
                return sector_id, "listen"
            return sector_id, "clue" if sector_id in viewed else "look"
    return None
