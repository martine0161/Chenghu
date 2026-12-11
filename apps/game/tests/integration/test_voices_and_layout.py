"""Witnesses are heard, not only read, and the player has to go and find them."""

from pathlib import Path

from modules.rumor.public import INTERROGATIONS, SILENCE_REACTION, SectorId, voice_lines
from modules.world.public import Vec3
from session import QUESTION_SEC, GameSession
from shared.clock import FakeClock
from shared.testing import skip_angle_hunt

AUDIO_DIR = Path(__file__).resolve().parents[2] / "assets" / "audio"


class RecordingAudio:
    def __init__(self) -> None:
        self.cues_played: list[str] = []

    def play_cue(self, cue_id: str) -> None:
        self.cues_played.append(cue_id)

    def is_voice_playing(self) -> bool:
        return False

    def start_ambience(self) -> None: ...

    def set_tension(self, voices: int) -> None: ...

    def set_paused(self, paused: bool) -> None: ...


def _interrogate_first_witness() -> tuple[GameSession, FakeClock, RecordingAudio]:
    clock, audio = FakeClock(), RecordingAudio()
    session = GameSession(clock=clock, audio=audio, skip_awakening=True)
    layout = session.snapshots()[1].layouts[0]
    skip_angle_hunt(session)
    for spot in (layout.clue_pos, layout.witness_pos):
        session._world.teleport_player(Vec3(spot.x, 1.7, spot.z))
        session.interact()
    return session, clock, audio


def _pick(session: GameSession, clock: FakeClock, *, correct: bool) -> int:
    clock.advance(1.0)
    answers = session.active_dialogue.answers
    option = next(i for i, a in enumerate(answers) if a.correct is correct)
    canonical = INTERROGATIONS[SectorId.PREJUDICE].questions[session.active_dialogue.step].answers
    index = canonical.index(answers[option])
    session.choose_dialogue_option(option + 1)
    return index


def test_every_spoken_line_has_a_recording() -> None:
    lines = voice_lines()
    # Per witness: the claim, the follow-up, five reactions and the silence.
    assert len(lines) == 3 * 8
    for line in lines:
        assert (AUDIO_DIR / f"{line.cue_id}.mp3").stat().st_size > 2000, line.cue_id
    assert SILENCE_REACTION in {line.text for line in lines}


def test_both_questions_and_every_reaction_are_spoken() -> None:
    session, clock, audio = _interrogate_first_witness()
    assert audio.cues_played[-1] == "witness_prejudice"

    wrong = _pick(session, clock, correct=False)
    assert f"reply_prejudice_0_{wrong}" in audio.cues_played

    _pick(session, clock, correct=True)
    assert audio.cues_played[-1] == "ask_prejudice"

    right = _pick(session, clock, correct=True)
    assert f"reply_prejudice_1_{right}" in audio.cues_played


def test_staying_silent_is_answered_out_loud() -> None:
    session, clock, audio = _interrogate_first_witness()
    clock.advance(QUESTION_SEC + 1)
    session.step()
    assert "silence_prejudice" in audio.cues_played


def test_the_witnesses_stand_at_alternating_sides_of_the_street() -> None:
    layouts = GameSession(clock=FakeClock(), skip_awakening=True).snapshots()[1].layouts
    sides = [layout.witness_pos.x for layout in layouts]
    assert all(abs(x) >= 4.0 for x in sides)
    assert sides[0] * sides[1] < 0 and sides[1] * sides[2] < 0


def test_each_witness_is_across_the_street_from_their_proof() -> None:
    for layout in GameSession(clock=FakeClock(), skip_awakening=True).snapshots()[1].layouts:
        assert layout.witness_pos.x * layout.clue_pos.x < 0
        assert layout.witness_pos.distance_xz(layout.decoy_pos) > 3.5


def test_dialogue_is_short_enough_to_read_at_a_glance() -> None:
    for interrogation in INTERROGATIONS.values():
        for question in interrogation.questions:
            assert len(question.witness_line) <= 62, question.witness_line
            for answer in question.answers:
                assert len(answer.text) <= 32, answer.text
                assert len(answer.reaction) <= 45, answer.reaction
