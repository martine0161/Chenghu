"""Pure domain model for Story Mode: Awakening, 3 Moral Scenes, and 4 Endings."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from shared.events import DomainEvent

from .events import BeliefEscalated, MatchEnded, SectorDebunked, TigerMaterialized


class SectorId(StrEnum):
    PREJUDICE = "prejudice"
    GOSSIP = "gossip"
    CONDEMNATION = "condemnation"


class SectorState(StrEnum):
    PENDING = "pending"
    CLUE_FOUND = "clue_found"
    DEBUNKED = "debunked"
    PANICKED = "panicked"


class GameOutcome(StrEnum):
    AWAKENING = "awakening"
    IN_PROGRESS = "in_progress"
    CLIMAX_CHASE = "climax_chase"
    VICTORY_FULL = "victory_full"
    VICTORY_BITTER = "victory_bitter"
    DEFEAT_CAUGHT = "defeat_caught"
    DEFEAT_TIMEOUT = "defeat_timeout"


@dataclass
class SectorInfo:
    id: SectorId
    name: str
    aura_label: str
    clue_text: str
    decoy_text: str
    witness_claim: str
    state: SectorState = SectorState.PENDING


def default_sectors() -> dict[SectorId, SectorInfo]:
    return {
        SectorId.PREJUDICE: SectorInfo(
            id=SectorId.PREJUDICE,
            name="Escena 1: El Prejuicio (Puesto de Sedas)",
            aura_label="Aura amarilla: codicia y sospecha hacia el forastero",
            clue_text="Tela naranja rasgada enganchada en un clavo del puesto.",
            decoy_text="Bolso cerrado del forastero: solo lleva ropa de viaje.",
            witness_claim="¡Vi rayas de tigre junto al carro del forastero, él lo trajo!",
        ),
        SectorId.GOSSIP: SectorInfo(
            id=SectorId.GOSSIP,
            name="Escena 2: El Chisme (Callejón del Medio)",
            aura_label="Aura roja: pánico contagioso sin haber visto nada",
            clue_text="Huellas de perro callejero junto a un cuenco de comida.",
            decoy_text="Un ladrillo roto en la esquina: lleva semanas ahí.",
            witness_claim="¡Todos dicen que la bestia destrozó las vasijas del callejón!",
        ),
        SectorId.CONDEMNATION: SectorInfo(
            id=SectorId.CONDEMNATION,
            name="Escena 3: La Condena (Plaza del Guardia)",
            aura_label="Aura violeta: miedo a parecer cobarde ante la multitud",
            clue_text="Rama de pino frente a un farol proyectando garras en el muro.",
            decoy_text="Una antorcha apagada en el suelo: no proyecta sombras.",
            witness_claim="¡Dos ya lo vieron! ¡Dame una razón o doy la orden de caza!",
        ),
    }


@dataclass
class RumorState:
    """Aggregate root governing the 5-minute story, 3 scenes, and 4 outcomes."""

    match_duration_sec: float = 300.0
    panic_interval_sec: float = 120.0
    climax_duration_sec: float = 12.0
    max_voices: int = 3
    belief_voices: int = 1
    elapsed_sec: float = 0.0
    climax_remaining_sec: float = 0.0
    _stall_timer_sec: float = 0.0
    outcome: GameOutcome = GameOutcome.AWAKENING
    sectors: dict[SectorId, SectorInfo] = field(default_factory=default_sectors)

    @property
    def remaining_sec(self) -> float:
        return max(0.0, self.match_duration_sec - self.elapsed_sec)

    @property
    def debunked_count(self) -> int:
        return sum(1 for s in self.sectors.values() if s.state == SectorState.DEBUNKED)

    @property
    def resolved_count(self) -> int:
        return sum(
            1
            for s in self.sectors.values()
            if s.state in (SectorState.DEBUNKED, SectorState.PANICKED)
        )

    def finish_awakening(self) -> None:
        if self.outcome == GameOutcome.AWAKENING:
            self.outcome = GameOutcome.IN_PROGRESS

    def inspect_clue(self, sector_id: SectorId) -> list[DomainEvent]:
        if self.outcome != GameOutcome.IN_PROGRESS:
            return []
        sector = self.sectors[sector_id]
        if sector.state == SectorState.PENDING:
            sector.state = SectorState.CLUE_FOUND
        return []

    def confront_witness(self, sector_id: SectorId, present_evidence: bool) -> list[DomainEvent]:
        if self.outcome != GameOutcome.IN_PROGRESS:
            return []

        sector = self.sectors[sector_id]
        if sector.state in (SectorState.DEBUNKED, SectorState.PANICKED):
            return []

        events: list[DomainEvent] = []
        if present_evidence and sector.state == SectorState.CLUE_FOUND:
            sector.state = SectorState.DEBUNKED
            self._stall_timer_sec = 0.0
            events.append(SectorDebunked(sector_id=sector_id.value))
            events.extend(self._check_story_completion())
            return events

        sector.state = SectorState.PANICKED
        events.extend(self._escalate_belief("Witness panicked without evidence"))
        if self.outcome == GameOutcome.IN_PROGRESS:
            events.extend(self._check_story_completion())
        return events

    def _check_story_completion(self) -> list[DomainEvent]:
        if self.resolved_count < len(self.sectors):
            return []
        if self.belief_voices <= 1:
            self.outcome = GameOutcome.VICTORY_FULL
        else:
            self.outcome = GameOutcome.VICTORY_BITTER
        return [MatchEnded(outcome=self.outcome.value)]

    def tick(self, dt: float) -> list[DomainEvent]:
        if dt <= 0:
            return []

        events: list[DomainEvent] = []
        if self.outcome == GameOutcome.IN_PROGRESS:
            self.elapsed_sec += dt
            self._stall_timer_sec += dt

            if self._stall_timer_sec >= self.panic_interval_sec:
                self._stall_timer_sec -= self.panic_interval_sec
                events.extend(self._escalate_belief("Collective panic escalated over time"))

            if self.outcome == GameOutcome.IN_PROGRESS and self.elapsed_sec >= self.match_duration_sec:
                self.outcome = GameOutcome.DEFEAT_TIMEOUT
                events.append(MatchEnded(outcome=self.outcome.value))
            return events

        if self.outcome == GameOutcome.CLIMAX_CHASE:
            self.climax_remaining_sec = max(0.0, self.climax_remaining_sec - dt)
            if self.climax_remaining_sec <= 0.0:
                self.outcome = GameOutcome.DEFEAT_CAUGHT
                events.append(MatchEnded(outcome=self.outcome.value))
            return events

        return []

    def mark_caught_by_tiger(self) -> list[DomainEvent]:
        if self.outcome != GameOutcome.CLIMAX_CHASE:
            return []
        self.outcome = GameOutcome.DEFEAT_CAUGHT
        return [MatchEnded(outcome=self.outcome.value)]

    def mark_escaped_gate(self) -> list[DomainEvent]:
        if self.outcome != GameOutcome.CLIMAX_CHASE:
            return []
        self.outcome = GameOutcome.VICTORY_BITTER
        return [MatchEnded(outcome=self.outcome.value)]

    def _escalate_belief(self, reason: str) -> list[DomainEvent]:
        if self.belief_voices >= self.max_voices:
            return []
        self.belief_voices += 1
        events: list[DomainEvent] = [BeliefEscalated(voices=self.belief_voices, reason=reason)]
        if self.belief_voices >= self.max_voices:
            self.outcome = GameOutcome.CLIMAX_CHASE
            self.climax_remaining_sec = self.climax_duration_sec
            events.append(TigerMaterialized(climax_seconds=self.climax_duration_sec))
        return events
