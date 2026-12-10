"""Pausing freezes the story; ambience and footsteps follow the player."""

import numpy as np
from modules.audio.infrastructure.ambience import (
    synthesize_heartbeat_loop,
    synthesize_market_loop,
)
from modules.audio.public import NullAudioAdapter
from session import GameSession
from shared.clock import FakeClock, PausableClock


def test_pausing_stops_the_match_timer() -> None:
    base = FakeClock()
    clock = PausableClock(base)
    session = GameSession(clock=clock, skip_awakening=True)
    base.advance(10.0)
    session.step()
    before = session.snapshots()[0].remaining_sec

    clock.pause()
    base.advance(200.0)
    session.step()
    assert session.snapshots()[0].remaining_sec == before

    clock.resume()
    base.advance(5.0)
    session.step()
    assert abs(session.snapshots()[0].remaining_sec - (before - 5.0)) < 1e-6


def test_ambience_starts_with_the_match_and_footsteps_follow_walking() -> None:
    clock = FakeClock()
    audio = NullAudioAdapter()
    session = GameSession(clock=clock, started=False, audio=audio)
    assert not audio.ambience_on
    session.start()
    assert audio.ambience_on
    clock.advance(3.0)
    session.step()
    session.interact()

    for _ in range(10):
        clock.advance(0.1)
        session.step()
    assert "footstep" not in audio.cues_played

    for _ in range(30):
        clock.advance(0.1)
        session.step(strafe=1.0)
    assert audio.cues_played.count("footstep") >= 3


def test_ambient_loops_are_audible_and_never_clip() -> None:
    for loop in (synthesize_market_loop(), synthesize_heartbeat_loop(2), synthesize_heartbeat_loop(3)):
        assert loop.dtype == np.int16
        assert loop.size > 8000  # at least one full heartbeat
        assert 500 < int(np.abs(loop.astype(np.int32)).max()) < 32767
    assert synthesize_heartbeat_loop(3).size < synthesize_heartbeat_loop(2).size  # faster beat
