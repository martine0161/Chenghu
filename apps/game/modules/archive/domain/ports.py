"""Archive domain ports."""

from __future__ import annotations

from typing import Protocol

from packages.contracts import CollectiveRumorStats, MatchResultCreate, MatchResultResponse


class MatchArchivePort(Protocol):
    """Port for recording completed matches and reading collective stats."""

    def record(self, payload: MatchResultCreate) -> MatchResultResponse:
        """Persist a completed match result."""
        ...

    def stats(self) -> CollectiveRumorStats:
        """Return aggregated collective rumor statistics."""
        ...
