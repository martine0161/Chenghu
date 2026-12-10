"""HTTP API adapter with automatic offline fallback to LocalJsonArchiveAdapter."""

from __future__ import annotations

import httpx

from packages.contracts import CollectiveRumorStats, MatchResultCreate, MatchResultResponse

from ..domain.ports import MatchArchivePort
from .local_json import LocalJsonArchiveAdapter


class HttpApiArchiveAdapter(MatchArchivePort):
    """Sends match telemetry to apps/api; falls back to local JSON on network or reply failure."""

    def __init__(
        self,
        base_url: str,
        fallback: LocalJsonArchiveAdapter | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._fallback = fallback or LocalJsonArchiveAdapter()
        self._client = client or httpx.Client(base_url=self._base_url, timeout=1.5)

    def record(self, payload: MatchResultCreate) -> MatchResultResponse:
        try:
            resp = self._client.post("/api/matches", json=payload.model_dump(mode="json"))
            resp.raise_for_status()
            return MatchResultResponse.model_validate(resp.json())
        except (httpx.HTTPError, ValueError):
            return self._fallback.record(payload)

    def stats(self) -> CollectiveRumorStats:
        try:
            resp = self._client.get("/api/stats")
            resp.raise_for_status()
            return CollectiveRumorStats.model_validate(resp.json())
        except (httpx.HTTPError, ValueError):
            return self._fallback.stats()
