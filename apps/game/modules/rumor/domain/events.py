"""Domain events emitted by the rumor module."""

from __future__ import annotations

from dataclasses import dataclass

from shared.events import DomainEvent


@dataclass(frozen=True)
class BeliefEscalated(DomainEvent):
    voices: int
    reason: str


@dataclass(frozen=True)
class SectorDebunked(DomainEvent):
    sector_id: str


@dataclass(frozen=True)
class TigerMaterialized(DomainEvent):
    climax_seconds: float


@dataclass(frozen=True)
class MatchEnded(DomainEvent):
    outcome: str
