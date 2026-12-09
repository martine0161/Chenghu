"""Unit tests for shared contracts."""

import pytest
from pydantic import ValidationError

from packages.contracts import EndingType, MatchResultCreate


def test_match_result_create_validates_bounds() -> None:
    payload = MatchResultCreate(
        player_alias="Estudiante",
        outcome=EndingType.VICTORY_FULL,
        belief_voices=1,
        debunked_count=3,
        elapsed_sec=210.5,
    )
    assert payload.outcome == EndingType.VICTORY_FULL

    with pytest.raises(ValidationError):
        MatchResultCreate(
            outcome=EndingType.DEFEAT_CAUGHT,
            belief_voices=4,
            debunked_count=0,
            elapsed_sec=100.0,
        )
