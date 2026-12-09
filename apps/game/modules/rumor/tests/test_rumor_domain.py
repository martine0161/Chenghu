"""Unit tests for the Story Mode rumor domain and all 4 endings."""

from modules.rumor.public import (
    BeliefEscalated,
    GameOutcome,
    RumorService,
    SectorId,
    SectorState,
    TigerMaterialized,
)
from shared.clock import FakeClock
from shared.events import EventBus


def test_initial_state_starts_in_awakening_at_one_voice() -> None:
    clock = FakeClock()
    service = RumorService(clock=clock, event_bus=EventBus())
    snap = service.snapshot()

    assert snap.belief_voices == 1
    assert snap.remaining_sec == 300.0
    assert snap.outcome == GameOutcome.AWAKENING


def test_debunking_all_three_scenes_yields_victory_full() -> None:
    clock = FakeClock()
    service = RumorService(clock=clock, event_bus=EventBus())
    service.finish_awakening()

    for sector_id in (SectorId.PREJUDICE, SectorId.GOSSIP, SectorId.CONDEMNATION):
        service.inspect_clue(sector_id)
        service.confront_witness(sector_id, present_evidence=True)

    snap = service.snapshot()
    assert snap.debunked_count == 3
    assert snap.outcome == GameOutcome.VICTORY_FULL


def test_two_debunked_and_one_panicked_yields_victory_bitter() -> None:
    clock = FakeClock()
    service = RumorService(clock=clock, event_bus=EventBus())
    service.finish_awakening()

    # Scene 1 panicked (+1 voice -> 2/3), Scenes 2 & 3 debunked
    service.confront_witness(SectorId.PREJUDICE, present_evidence=False)
    for sector_id in (SectorId.GOSSIP, SectorId.CONDEMNATION):
        service.inspect_clue(sector_id)
        service.confront_witness(sector_id, present_evidence=True)

    snap = service.snapshot()
    assert snap.belief_voices == 2
    assert snap.debunked_count == 2
    assert snap.outcome == GameOutcome.VICTORY_BITTER


def test_two_panics_trigger_three_voices_and_tiger_climax() -> None:
    clock = FakeClock()
    bus = EventBus()
    events: list[object] = []
    bus.subscribe(BeliefEscalated, events.append)
    bus.subscribe(TigerMaterialized, events.append)

    service = RumorService(clock=clock, event_bus=bus)
    service.finish_awakening()
    service.confront_witness(SectorId.PREJUDICE, present_evidence=False)
    assert service.snapshot().belief_voices == 2
    assert service.sector_state(SectorId.PREJUDICE) == SectorState.PANICKED

    service.confront_witness(SectorId.GOSSIP, present_evidence=True)  # No clue yet
    snap = service.snapshot()
    assert snap.belief_voices == 3
    assert snap.outcome == GameOutcome.CLIMAX_CHASE
    assert any(isinstance(e, TigerMaterialized) for e in events)


def test_timeout_at_300_seconds_ends_in_defeat_timeout() -> None:
    clock = FakeClock()
    service = RumorService(clock=clock, event_bus=EventBus())
    service.finish_awakening()

    clock.advance(110.0)
    service.update()
    service.inspect_clue(SectorId.PREJUDICE)
    service.confront_witness(SectorId.PREJUDICE, present_evidence=True)

    clock.advance(190.0)
    snap = service.update()
    assert snap.outcome == GameOutcome.DEFEAT_TIMEOUT
