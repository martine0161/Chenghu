"""The interrogation script must not give the right answer away."""

import pytest
from modules.rumor.public import INTERROGATIONS, SectorId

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
