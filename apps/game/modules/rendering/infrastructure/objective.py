"""What the player should do next, for the arrow and the highlighted scene."""

from __future__ import annotations


def next_objective(
    order: list[str],
    states: dict[str, str],
    heard: tuple[str, ...] = (),
    solved: tuple[str, ...] = (),
) -> tuple[str, str] | None:
    """The sector to go to and what to do there.

    "listen" to the witness, find the "clue", find the "angle" from which it makes
    sense, then go back to the "witness". A proof already in hand wins over the
    story order.
    """
    for sector_id in order:
        if states.get(sector_id, "pending") == "clue_found":
            return sector_id, "witness" if sector_id in solved else "angle"
    for sector_id in order:
        if states.get(sector_id, "pending") == "pending":
            return sector_id, "clue" if sector_id in heard else "listen"
    return None
