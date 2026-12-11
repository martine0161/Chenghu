"""The two-question interrogation of every witness.

Writing rule: the three answers of a question share the same grammatical form and a
similar length, so only their meaning tells them apart.
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import SectorId


@dataclass(frozen=True)
class Answer:
    text: str
    reaction: str
    correct: bool = False


@dataclass(frozen=True)
class Question:
    step_label: str
    witness_line: str
    answers: tuple[Answer, Answer, Answer]


@dataclass(frozen=True)
class Interrogation:
    speaker: str
    questions: tuple[Question, Question]


# Shown after a mistake: how to think, never which option.
STEP_HINTS = (
    "Pista: pregunta algo que ponga a prueba lo que de verdad vio.",
    "Pista: vuelve a leer tu prueba. Un detalle lo explica.",
)

SILENCE_REACTION = "¿Se queda callado? ¡Usted también lo cree!"

INTERROGATIONS: dict[SectorId, Interrogation] = {
    SectorId.PREJUDICE: Interrogation(
        speaker="La vendedora de sedas",
        questions=(
            Question(
                step_label="Duda de su historia",
                witness_line="¡Vi rayas naranjas y negras junto al carro del forastero!",
                answers=(
                    Answer("¿Esas rayas se movían?", "Quietas... colgaban ahí.", correct=True),
                    Answer("¿Esas rayas eran grandes?", "¡Enormes! ¡Así de anchas!"),
                    Answer("¿Estaba ahí el forastero?", "¡Ahí mismo! ¡Claro, él la trajo!"),
                ),
            ),
            Question(
                step_label="Demuestra qué eran",
                witness_line="Quietas, sí... Pero, ¿qué otra cosa iban a ser?",
                answers=(
                    Answer("Su propia seda, recién teñida.", "Es... mi seda. La teñí esta tarde.", correct=True),
                    Answer("Una capa rasgada en el clavo.", "¡Rasgada! ¡La bestia lo atacó!"),
                    Answer("Una alfombra vieja de su carro.", "¡Ese hombre no vende alfombras!"),
                ),
            ),
        ),
    ),
    SectorId.GOSSIP: Interrogation(
        speaker="El muchacho del callejón",
        questions=(
            Question(
                step_label="Duda de su historia",
                witness_line="¡El mercader gritó que por aquí pasó un tigre!",
                answers=(
                    Answer("¿Y tú qué viste?", "Nada... solo las huellas.", correct=True),
                    Answer("¿Quién más lo vio?", "¡Media calle lo escuchó!"),
                    Answer("¿Hacia dónde fue?", "¡Todos corrieron a la plaza!"),
                ),
            ),
            Question(
                step_label="Demuestra qué pasó",
                witness_line="No lo vi... Pero algún animal dejó esas huellas.",
                answers=(
                    Answer("Un perro que vino a comer.", "Las uñas... ¡El perro del carnicero!", correct=True),
                    Answer("Un gato de huellas pequeñas.", "¿Un gato tira vasijas así? ¡No!"),
                    Answer("Un cerdo buscando huesos.", "¿Y las pezuñas? ¡Eso tiene uñas!"),
                ),
            ),
        ),
    ),
    SectorId.CONDEMNATION: Interrogation(
        speaker="La magistrada de la plaza",
        questions=(
            Question(
                step_label="Duda de su historia",
                witness_line="¡Ya somos dos! ¡Mire esas garras gigantes en el muro!",
                answers=(
                    Answer("¿Se mueven con el viento?", "Ahora que lo dice... sí.", correct=True),
                    Answer("¿Vienen hacia nosotros?", "¡Directo hacia aquí!"),
                    Answer("¿Las vieron los otros?", "¡Los dos! ¡Y con usted, tres!"),
                ),
            ),
            Question(
                step_label="Demuestra qué es",
                witness_line="Se mecen, sí... Entonces, ¿qué es lo que se mueve?",
                answers=(
                    Answer("Un pino que tapa la luz.", "Una rama... Era solo una rama.", correct=True),
                    Answer("Un guante junto al farol.", "¿Un guante tan grande? ¡No!"),
                    Answer("Un trapo de cinco puntas.", "¡Un trapo no mueve los dedos!"),
                ),
            ),
        ),
    ),
}


@dataclass(frozen=True)
class VoiceLine:
    """One line a witness says out loud; `cue_id` names its recording."""

    cue_id: str
    sector_id: SectorId
    text: str


def reply_cue(sector_id: SectorId, step: int, answer: Answer) -> str:
    index = INTERROGATIONS[sector_id].questions[step].answers.index(answer)
    return f"reply_{sector_id.value}_{step}_{index}"


def voice_lines() -> list[VoiceLine]:
    """Everything the witnesses say, so no line is left for the player to read alone."""
    lines: list[VoiceLine] = []
    for sector_id, interrogation in INTERROGATIONS.items():
        first, second = interrogation.questions
        lines.append(VoiceLine(f"witness_{sector_id.value}", sector_id, first.witness_line))
        lines.append(VoiceLine(f"ask_{sector_id.value}", sector_id, second.witness_line))
        for step, question in enumerate(interrogation.questions):
            for answer in question.answers:
                # A right first answer leads straight into the follow-up line.
                if step == 0 and answer.correct:
                    continue
                lines.append(VoiceLine(reply_cue(sector_id, step, answer), sector_id, answer.reaction))
        lines.append(VoiceLine(f"silence_{sector_id.value}", sector_id, SILENCE_REACTION))
    return lines
