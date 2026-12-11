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
    option_truth_text: str = "Presentar la prueba real"
    option_wrong_text: str = "Restarle importancia sin refutar"
    state: SectorState = SectorState.PENDING


def default_sectors() -> dict[SectorId, SectorInfo]:
    return {
        SectorId.PREJUDICE: SectorInfo(
            id=SectorId.PREJUDICE,
            name="Escena 1: El Prejuicio (Puesto de Sedas)",
            aura_label="Aura amarilla: sospecha hacia el forastero",
            clue_text="Una tela naranja y negra en un clavo. Mancha los dedos.",
            decoy_text="Bolso cerrado del forastero: solo lleva especias y monedas extranjeras.",
            witness_claim="¡Vi rayas naranjas y negras junto al carro del forastero!",
            option_truth_text="Era tu propia seda naranja enganchada en el clavo",
            option_wrong_text="El forastero solo trae especias, déjalo en paz",
        ),
        SectorId.GOSSIP: SectorInfo(
            id=SectorId.GOSSIP,
            name="Escena 2: El Chisme (Callejón de Vasijas)",
            aura_label="Aura roja: pánico contagioso por oídas",
            clue_text="Huellas pequeñas con uñas, junto a un cuenco con huesos.",
            decoy_text="Una vasija vieja rajada con telarañas secas adentro.",
            witness_claim="¡El mercader gritó que por aquí pasó un tigre!",
            option_truth_text="Las huellas tienen uñas: es un perro, no un tigre",
            option_wrong_text="Esa vasija ya estaba vieja y rota desde antes",
        ),
        SectorId.CONDEMNATION: SectorInfo(
            id=SectorId.CONDEMNATION,
            name="Escena 3: La Condena (Plaza de la Pagoda)",
            aura_label="Aura violeta: presión social y miedo a dudar",
            clue_text="Una rama de pino de cinco puntas, torcida junto al farol.",
            decoy_text="Una lanza caída junto al puesto de guardia.",
            witness_claim="¡Ya somos dos! ¡Mire esas garras gigantes en el muro!",
            option_truth_text="Mira el farol: es la sombra de una rama de pino",
            option_wrong_text="Baja la guardia, nadie vio al tigre en persona",
        ),
    }


@dataclass
class RumorState:
    """Aggregate root governing the 5-minute story, 3 scenes, and 4 outcomes."""

    match_duration_sec: float = 300.0
    panic_interval_sec: float = 180.0
    climax_duration_sec: float = 14.0
    max_voices: int = 3
    belief_voices: int = 1
    warnings_left: int = 1
    convinced_by: set[SectorId] = field(default_factory=set)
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

    def make_mistake(self, reason: str) -> list[DomainEvent]:
        """A wrong or missing answer feeds the rumor; the witness can still be convinced."""
        if self.outcome != GameOutcome.IN_PROGRESS:
            return []
        return self._escalate_belief(reason)

    def answer_wrong(self, sector_id: SectorId, reason: str) -> list[DomainEvent]:
        """The first wrong answer only warns. After it, each witness can convince one person."""
        if self.outcome != GameOutcome.IN_PROGRESS:
            return []
        if self.warnings_left > 0:
            self.warnings_left -= 1
            return []
        if sector_id in self.convinced_by:
            return []
        self.convinced_by.add(sector_id)
        return self.make_mistake(reason)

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
            self.elapsed_sec = min(self.match_duration_sec, self.elapsed_sec + dt)
            self.climax_remaining_sec = max(0.0, self.climax_remaining_sec - dt)
            if self.climax_remaining_sec <= 0.0:
                out_of_time = self.remaining_sec <= 0.0
                self.outcome = (
                    GameOutcome.DEFEAT_TIMEOUT if out_of_time else GameOutcome.DEFEAT_CAUGHT
                )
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
        # Outrunning the tiger only counts if at least one lie was taken apart.
        self.outcome = (
            GameOutcome.VICTORY_BITTER if self.debunked_count else GameOutcome.DEFEAT_CAUGHT
        )
        return [MatchEnded(outcome=self.outcome.value)]

    def _escalate_belief(self, reason: str) -> list[DomainEvent]:
        if self.belief_voices >= self.max_voices:
            return []
        self.belief_voices += 1
        events: list[DomainEvent] = [BeliefEscalated(voices=self.belief_voices, reason=reason)]
        if self.belief_voices >= self.max_voices:
            self.outcome = GameOutcome.CLIMAX_CHASE
            # The chase is part of the 5-minute match, never added on top of it.
            self.climax_remaining_sec = min(self.climax_duration_sec, self.remaining_sec)
            events.append(TigerMaterialized(climax_seconds=self.climax_remaining_sec))
        return events
