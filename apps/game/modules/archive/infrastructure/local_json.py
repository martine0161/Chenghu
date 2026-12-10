"""Offline-first local JSON adapter for MatchArchivePort."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from pydantic import TypeAdapter

from packages.contracts import (
    CollectiveRumorStats,
    EndingType,
    MatchResultCreate,
    MatchResultResponse,
)

from ..domain.ports import MatchArchivePort

_HISTORY = TypeAdapter(list[MatchResultResponse])
_LOG = logging.getLogger(__name__)


class LocalJsonArchiveAdapter(MatchArchivePort):
    """Zero-network JSON file persistence, infallible for live demos."""

    def __init__(self, file_path: Path | None = None) -> None:
        self._path = file_path or Path("data/local_matches.json")

    def _load_all(self) -> list[MatchResultResponse] | None:
        """Return the history, or ``None`` when it exists but cannot be read right now."""
        if not self._path.exists():
            return []
        try:
            return _HISTORY.validate_json(self._path.read_text(encoding="utf-8"))
        except ValueError:
            self._quarantine()
            return []
        except OSError:
            return None

    def _quarantine(self) -> None:
        """Keep the unreadable file aside so a new history can start."""
        try:
            self._path.replace(self._path.with_name(self._path.name + ".bak"))
        except OSError:
            pass

    def _save_all(self, items: list[MatchResultResponse]) -> None:
        serialized = [item.model_dump(mode="json") for item in items]
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps(serialized, indent=2), encoding="utf-8")
        except OSError as error:
            # Telemetry must never take the game down.
            _LOG.warning("Match history not saved to %s: %s", self._path, error)

    def record(self, payload: MatchResultCreate) -> MatchResultResponse:
        items = self._load_all()
        next_id = (max((i.id for i in items or []), default=0)) + 1
        entry = MatchResultResponse(id=next_id, **payload.model_dump())
        # Never overwrite a history we could not read.
        if items is not None:
            self._save_all([*items, entry])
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
