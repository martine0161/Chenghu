"""Where the on-screen arrow points."""

from modules.rendering.infrastructure.objective import next_objective

ORDER = ["prejudice", "gossip", "condemnation"]


def test_a_proof_already_found_comes_first() -> None:
    states = {"prejudice": "pending", "gossip": "pending", "condemnation": "clue_found"}

    assert next_objective(ORDER, states) == ("condemnation", "angle")
    assert next_objective(ORDER, states, solved=("condemnation",)) == ("condemnation", "witness")


def test_without_a_proof_in_hand_the_story_order_applies() -> None:
    states = {"prejudice": "debunked", "gossip": "pending", "condemnation": "pending"}

    assert next_objective(ORDER, states) == ("gossip", "listen")
    assert next_objective(ORDER, states, heard=("gossip",)) == ("gossip", "clue")


def test_nothing_left_means_no_arrow() -> None:
    assert next_objective(ORDER, dict.fromkeys(ORDER, "debunked")) is None
