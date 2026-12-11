"""Sends results on a thread, so a slow network never freezes the ending."""

from __future__ import annotations

import threading

from packages.contracts import CollectiveRumorStats, MatchResultCreate, MatchResultResponse

from ..domain.ports import MatchArchivePort


class BackgroundArchive(MatchArchivePort):
    """Records without waiting; closing the game still lets the upload finish."""

    def __init__(self, inner: MatchArchivePort) -> None:
        self._inner = inner

    def record(self, payload: MatchResultCreate) -> MatchResultResponse:
        threading.Thread(target=self._inner.record, args=(payload,)).start()
        # The real id is assigned by the server; nobody in the game reads it.
        return MatchResultResponse(id=0, **payload.model_dump())

    def stats(self) -> CollectiveRumorStats:
        return self._inner.stats()
