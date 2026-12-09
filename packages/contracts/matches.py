"""Shared Pydantic v2 contracts between apps/game and apps/api."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class EndingType(StrEnum):
    VICTORY_FULL = "victory_full"
    VICTORY_BITTER = "victory_bitter"
    DEFEAT_CAUGHT = "defeat_caught"
    DEFEAT_TIMEOUT = "defeat_timeout"


class MatchResultCreate(BaseModel):
    player_alias: str = Field(default="Watchman", min_length=1, max_length=32)
    outcome: EndingType
    belief_voices: int = Field(ge=1, le=3)
    debunked_count: int = Field(ge=0, le=3)
    elapsed_sec: float = Field(ge=0.0, le=300.0)


class MatchResultResponse(MatchResultCreate):
    id: int
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class CollectiveRumorStats(BaseModel):
    total_matches: int = 0
    victory_full_count: int = 0
    victory_bitter_count: int = 0
    tiger_born_count: int = 0
    timeout_count: int = 0
    fastest_full_victory_sec: float | None = None
