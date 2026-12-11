"""What plays behind the results screen."""

import itertools
import math

import pytest
from modules.rendering.infrastructure.city_gate import DOOR_WIDTH, GATE_Z
from modules.rendering.infrastructure.ending_scene import ENDED, ending_shot, violence

TIMES = [t / 10 for t in range(600)]


@pytest.mark.parametrize("outcome", ["awakening", "in_progress", "climax_chase"])
def test_nothing_changes_while_the_match_is_going(outcome: str) -> None:
    assert ending_shot(outcome, False, 1.0) is None


@pytest.mark.parametrize(
    ("outcome", "escaped"),
    [("victory_full", False), ("victory_bitter", True), ("defeat_caught", True)],
)
def test_whoever_gets_out_is_seen_walking_away(outcome: str, escaped: bool) -> None:
    start, later = ending_shot(outcome, escaped, 0.0), ending_shot(outcome, escaped, 40.0)

    assert start.tiger is None
    assert start.walker[1] < GATE_Z < later.walker[1]  # out through the gate
    assert later.stride == 0.0  # and there it stops


@pytest.mark.parametrize("outcome", ["defeat_caught", "defeat_timeout"])
def test_whoever_loses_has_the_tiger_on_top(outcome: str) -> None:
    shot = ending_shot(outcome, False, 0.0)

    assert shot.walker is None
    assert math.dist(shot.camera, shot.tiger) < 3.5


def test_the_walk_is_slow_and_the_camera_never_goes_through_the_wall() -> None:
    shots = [ending_shot("victory_full", False, t) for t in TIMES]

    for before, after in itertools.pairwise(shots):
        assert 0.0 <= after.walker[1] - before.walker[1] < 0.07  # under 0.7 m/s
    assert all(shot.camera[2] < GATE_Z - 3.0 for shot in shots)
    # The figure passes through the doorway, not through the bricks.
    assert all(abs(shot.walker[0]) < DOOR_WIDTH / 2 for shot in shots)


def test_the_shaking_is_strong_at_first_and_gentle_under_the_text() -> None:
    assert violence(0.0) == pytest.approx(1.0)
    assert violence(8.0) < 0.2
    late = [ending_shot("defeat_caught", False, t) for t in TIMES if t > 8.0]
    assert max(abs(s.roll_deg - 4.0) for s in late) < 3.0
    assert max(abs(s.roll_deg - 4.0) for s in late) > 0.5  # but never frozen


def test_every_ending_has_a_scene() -> None:
    assert all(ending_shot(outcome, False, 2.0) is not None for outcome in ENDED)
