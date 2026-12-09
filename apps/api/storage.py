"""SQLite persistence for Chenghu collective match statistics."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from packages.contracts import (
    CollectiveRumorStats,
    EndingType,
    MatchResultCreate,
    MatchResultResponse,
)


class SqliteMatchStore:
    """Thread-safe SQLite store for match results and collective rumor stats."""

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS matches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_alias TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    belief_voices INTEGER NOT NULL,
                    debunked_count INTEGER NOT NULL,
                    elapsed_sec REAL NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def save_match(self, payload: MatchResultCreate) -> MatchResultResponse:
        now = datetime.now(UTC)
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO matches (player_alias, outcome, belief_voices, debunked_count, elapsed_sec, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.player_alias,
                    payload.outcome.value,
                    payload.belief_voices,
                    payload.debunked_count,
                    payload.elapsed_sec,
                    now.isoformat(),
                ),
            )
            row_id = int(cur.lastrowid or 0)
        return MatchResultResponse(
            id=row_id,
            created_at=now,
            **payload.model_dump(),
        )

    def list_recent(self, limit: int = 20) -> list[MatchResultResponse]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, player_alias, outcome, belief_voices, debunked_count, elapsed_sec, created_at
                FROM matches
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            MatchResultResponse(
                id=int(r["id"]),
                player_alias=str(r["player_alias"]),
                outcome=EndingType(str(r["outcome"])),
                belief_voices=int(r["belief_voices"]),
                debunked_count=int(r["debunked_count"]),
                elapsed_sec=float(r["elapsed_sec"]),
                created_at=datetime.fromisoformat(str(r["created_at"])),
            )
            for r in rows
        ]

    def get_stats(self) -> CollectiveRumorStats:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN outcome = 'victory_full' THEN 1 ELSE 0 END) AS v_full,
                    SUM(CASE WHEN outcome = 'victory_bitter' THEN 1 ELSE 0 END) AS v_bitter,
                    SUM(CASE WHEN outcome = 'defeat_caught' THEN 1 ELSE 0 END) AS tiger_born,
                    SUM(CASE WHEN outcome = 'defeat_timeout' THEN 1 ELSE 0 END) AS timed_out,
                    MIN(CASE WHEN outcome = 'victory_full' THEN elapsed_sec ELSE NULL END) AS fastest
                FROM matches
                """
            ).fetchone()
        if row is None or int(row["total"] or 0) == 0:
            return CollectiveRumorStats()
        return CollectiveRumorStats(
            total_matches=int(row["total"]),
            victory_full_count=int(row["v_full"] or 0),
            victory_bitter_count=int(row["v_bitter"] or 0),
            tiger_born_count=int(row["tiger_born"] or 0),
            timeout_count=int(row["timed_out"] or 0),
            fastest_full_victory_sec=float(row["fastest"]) if row["fastest"] is not None else None,
        )
