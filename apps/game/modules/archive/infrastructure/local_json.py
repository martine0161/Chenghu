"""Offline-first local JSON adapter for MatchArchivePort."""

from __future__ import annotations

import json
from pathlib import Path

from packages.contracts import (
    CollectiveRumorStats,
    EndingType,
    MatchResultCreate,
    MatchResultResponse,
)

from ..domain.ports import MatchArchivePort


class LocalJsonArchiveAdapter(MatchArchivePort):
    """Zero-network JSON file persistence, infallible for live demos."""

    def __init__(self, file_path: Path | None = None) -> None:
        self._path = file_path or Path("data/local_matches.json")

    def _load_all(self) -> list[MatchResultResponse]:
        if not self._path.exists():
            return []
        raw = json.loads(self._path.read_text(encoding="utf-8"))
        return [MatchResultResponse.model_validate(item) for item in raw]

    def _save_all(self, items: list[MatchResultResponse]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        serialized = [item.model_dump(mode="json") for item in items]
        self._path.write_text(json.dumps(serialized, indent=2), encoding="utf-8")

    def record(self, payload: MatchResultCreate) -> MatchResultResponse:
        items = self._load_all()
        next_id = (max((i.id for i in items), default=0)) + 1
        entry = MatchResultResponse(id=next_id, **payload.model_dump())
        items.append(entry)
        self._save_all(items)
        return entry

    def stats(self) -> CollectiveRumorStats:
        items = self._load_all()
        if not items:
            return CollectiveRumorStats()
        full_times = [i.elapsed_sec for i in items if i.outcome == EndingType.VICTORY_FULL]
        return CollectiveRumorStats(
            total_matches=len(items),
            victory_full_count=sum(1 for i in items if i.outcome == EndingType.VICTORY_FULL),
            victory_bitter_count=sum(1 for i in items if i.outcome == EndingType.VICTORY_BITTER),
            tiger_born_count=sum(1 for i in items if i.outcome == EndingType.DEFEAT_CAUGHT),
            timeout_count=sum(1 for i in items if i.outcome == EndingType.DEFEAT_TIMEOUT),
            fastest_full_victory_sec=min(full_times) if full_times else None,
        )
