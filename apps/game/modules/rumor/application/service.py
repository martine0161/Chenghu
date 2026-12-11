"""Application service orchestrating the rumor domain."""

from __future__ import annotations

from dataclasses import dataclass

from shared.clock import ClockPort
from shared.events import EventBus

from ..domain.models import GameOutcome, RumorState, SectorId, SectorInfo, SectorState


@dataclass(frozen=True)
class RumorSnapshot:
    belief_voices: int
    max_voices: int
    remaining_sec: float
    climax_remaining_sec: float
    debunked_count: int
    total_sectors: int
    outcome: GameOutcome
    sectors: dict[SectorId, SectorInfo]


class RumorService:
    """Use-case facade for the rumor module."""

    def __init__(self, clock: ClockPort, event_bus: EventBus) -> None:
        self._clock = clock
        self._event_bus = event_bus
        self._state = RumorState()
        self._last_time = clock.now()

    def snapshot(self) -> RumorSnapshot:
        return RumorSnapshot(
            belief_voices=self._state.belief_voices,
            max_voices=self._state.max_voices,
            remaining_sec=self._state.remaining_sec,
            climax_remaining_sec=self._state.climax_remaining_sec,
            debunked_count=self._state.debunked_count,
            total_sectors=len(self._state.sectors),
            outcome=self._state.outcome,
            sectors=self._state.sectors,
        )

    def sector_state(self, sector_id: SectorId) -> SectorState:
        return self._state.sectors[sector_id].state

    def reset_clock(self) -> None:
        self._last_time = self._clock.now()

    def finish_awakening(self) -> None:
        self._state.finish_awakening()
        self._last_time = self._clock.now()

    def update(self) -> RumorSnapshot:
        now = self._clock.now()
        dt = max(0.0, now - self._last_time)
        self._last_time = now
        for event in self._state.tick(dt):
            self._event_bus.publish(event)
        return self.snapshot()

    def inspect_clue(self, sector_id: SectorId) -> None:
        for event in self._state.inspect_clue(sector_id):
            self._event_bus.publish(event)

    def confront_witness(self, sector_id: SectorId, present_evidence: bool) -> None:
        for event in self._state.confront_witness(sector_id, present_evidence):
            self._event_bus.publish(event)

    def make_mistake(self, reason: str) -> None:
        for event in self._state.make_mistake(reason):
            self._event_bus.publish(event)

    def answer_wrong(self, sector_id: SectorId, reason: str) -> bool:
        """Return True when the mistake was only a warning."""
        had_warning = self._state.warnings_left
        for event in self._state.answer_wrong(sector_id, reason):
            self._event_bus.publish(event)
        return self._state.warnings_left < had_warning

    def mark_caught_by_tiger(self) -> None:
        for event in self._state.mark_caught_by_tiger():
            self._event_bus.publish(event)

    def mark_escaped_gate(self) -> None:
        for event in self._state.mark_escaped_gate():
            self._event_bus.publish(event)
