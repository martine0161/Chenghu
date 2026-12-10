"""The interrogation script must not give the right answer away."""

import re

import pytest
from modules.rumor.public import INTERROGATIONS, RumorService, SectorId
from shared.clock import FakeClock
from shared.events import EventBus

QUESTIONS = [q for i in INTERROGATIONS.values() for q in i.questions]


def test_every_witness_has_two_questions_with_one_right_answer() -> None:
    assert set(INTERROGATIONS) == set(SectorId)
    assert len(QUESTIONS) == 6
    for question in QUESTIONS:
        assert [a.correct for a in question.answers].count(True) == 1


@pytest.mark.parametrize("question", QUESTIONS, ids=lambda q: q.witness_line[:24])
def test_answers_of_a_question_have_similar_length(question) -> None:
    lengths = [len(a.text) for a in question.answers]
    assert max(lengths) <= min(lengths) * 1.3


def test_length_never_points_at_the_right_answer() -> None:
    longest = shortest = 0
    for question in QUESTIONS:
        lengths = [len(a.text) for a in question.answers]
        right = next(len(a.text) for a in question.answers if a.correct)
        longest += right == max(lengths)
        shortest += right == min(lengths)
    assert longest <= len(QUESTIONS) // 2
    assert shortest <= len(QUESTIONS) // 2


def _stems(text: str) -> set[str]:
    return {word[:4] for word in re.findall(r"\w+", text.lower()) if len(word) >= 4}


@pytest.mark.parametrize("sector_id", list(SectorId))
def test_matching_words_with_the_clue_never_finds_the_answer(sector_id: SectorId) -> None:
    clue = _stems(RumorService(clock=FakeClock(), event_bus=EventBus()).snapshot().sectors[sector_id].clue_text)
    answers = INTERROGATIONS[sector_id].questions[1].answers
    right = next(len(_stems(a.text) & clue) for a in answers if a.correct)
    assert max(len(_stems(a.text) & clue) for a in answers if not a.correct) > right


# Any option that brings in the beast is dismissed without looking at the proof.
BEAST_WORDS = ("tigre", "bestia", "fiera", "piel", "sangre", "garra")


@pytest.mark.parametrize("sector_id", list(SectorId))
def test_wrong_explanations_are_as_everyday_as_the_right_one(sector_id: SectorId) -> None:
    for answer in INTERROGATIONS[sector_id].questions[1].answers:
        if not answer.correct:
            assert not any(word in answer.text.lower() for word in BEAST_WORDS), answer.text
