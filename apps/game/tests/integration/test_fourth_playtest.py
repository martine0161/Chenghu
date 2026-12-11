"""Fourth playtest: answers that felt fixed, proof before witness, a proof seen only once."""

import itertools
import random
from collections import Counter

import pytest
from modules.rendering.infrastructure.objective import next_objective
from modules.world.public import Vec3
from session import GameSession
from shared.clock import FakeClock
from shared.testing import skip_angle_hunt


def _go(session: GameSession, spot: Vec3) -> None:
    session._world.teleport_player(Vec3(spot.x, 1.7, spot.z))


def _right_answer_places(seed: int) -> list[int]:
    """Play a perfect match and note which key was right each time."""
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True, rng=random.Random(seed))
    skip_angle_hunt(session)
    places = []
    for layout in session.snapshots()[1].layouts:
        for spot in (layout.clue_pos, layout.witness_pos):
            _go(session, spot)
            session.dismiss_clue_card()
            session.interact()
        for _ in range(2):
            clock.advance(1.1)
            answers = session.active_dialogue.answers
            place = next(i for i, a in enumerate(answers, start=1) if a.correct)
            places.append(place)
            session.choose_dialogue_option(place)
    return places


@pytest.mark.parametrize("seed", range(40))
def test_the_right_answer_uses_every_key_and_never_repeats_back_to_back(seed: int) -> None:
    places = _right_answer_places(seed)

    assert Counter(places) == {1: 2, 2: 2, 3: 2}
    assert all(a != b for a, b in itertools.pairwise(places))


def test_the_player_meets_each_witness_before_their_proof() -> None:
    _, world = GameSession(clock=FakeClock()).snapshots()

    for layout in world.layouts:
        # The street is walked from high z to low z.
        assert layout.witness_pos.z - layout.clue_pos.z >= 4.0, layout.sector_id


def test_a_proof_can_be_looked_at_again() -> None:
    session = GameSession(clock=FakeClock(), skip_awakening=True)
    _go(session, session.snapshots()[1].layouts[0].clue_pos)
    session.interact()
    session.interact()  # close it
    assert session.clue_card() is None

    assert session.prompt_lines()[0] == "Pulsa [E] para examinar el objeto"
    session.interact()

    assert session.clue_card() == "prejudice"


def test_the_arrow_leads_through_the_four_steps() -> None:
    order = ["prejudice", "gossip", "condemnation"]
    pending = dict.fromkeys(order, "pending")

    assert next_objective(order, pending) == ("prejudice", "listen")
    assert next_objective(order, pending, heard=("prejudice",)) == ("prejudice", "clue")
    found = {**pending, "prejudice": "clue_found"}
    assert next_objective(order, found, ("prejudice",)) == ("prejudice", "angle")
    assert next_objective(order, found, ("prejudice",), ("prejudice",)) == ("prejudice", "witness")


def test_walking_up_to_a_witness_counts_as_having_heard_them() -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)
    assert session.heard_witnesses() == ()

    witness = session.snapshots()[1].layouts[0].witness_pos
    _go(session, Vec3(witness.x, 0.0, witness.z + 3.0))
    clock.advance(0.1)
    session.step()

    assert session.heard_witnesses() == ("prejudice",)
