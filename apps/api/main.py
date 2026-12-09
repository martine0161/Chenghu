"""FastAPI application for Chenghu collective rumor telemetry and stats."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from packages.contracts import CollectiveRumorStats, MatchResultCreate, MatchResultResponse

from .storage import SqliteMatchStore


def create_app(db_path: Path | None = None) -> FastAPI:
    resolved_path = db_path or Path(os.getenv("CHENGHU_DB_PATH", "data/chenghu.db"))
    store = SqliteMatchStore(resolved_path)

    app = FastAPI(title="Chenghu API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/matches", response_model=MatchResultResponse, status_code=201)
    def record_match(payload: MatchResultCreate) -> MatchResultResponse:
        return store.save_match(payload)

    @app.get("/api/matches", response_model=list[MatchResultResponse])
    def list_matches(limit: int = 20) -> list[MatchResultResponse]:
        return store.list_recent(limit=max(1, min(100, limit)))

    @app.get("/api/stats", response_model=CollectiveRumorStats)
    def get_stats() -> CollectiveRumorStats:
        return store.get_stats()

    return app


app = create_app()
