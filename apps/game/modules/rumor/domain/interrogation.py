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


SILENCE_REACTION = "¿No dice nada? ¡Entonces usted también lo cree!"

INTERROGATIONS: dict[SectorId, Interrogation] = {
    SectorId.PREJUDICE: Interrogation(
        speaker="La vendedora de sedas",
        questions=(
            Question(
                step_label="Duda de su historia",
                witness_line="¡Vi rayas naranjas y negras junto al carro del forastero! ¡Él trajo una bestia!",
                answers=(
                    Answer(
                        "¿Las rayas se movían, o estuvieron quietas todo el tiempo?",
                        "Quietas... colgaban ahí. Pensé que la bestia estaba agazapada.",
                        correct=True,
                    ),
                    Answer(
                        "¿Las rayas se movían muy rápido cuando usted salió corriendo?",
                        "¡No me quedé a mirar! Corrí, ¡y usted debería hacer lo mismo!",
                    ),
                    Answer(
                        "¿El forastero estaba junto a su carro cuando usted las vio?",
                        "¡Ahí mismo, tan tranquilo! ¡Claro, si él la trajo!",
                    ),
                ),
            ),
            Question(
                step_label="Demuestra qué eran",
                witness_line="Quietas, sí... pero eran rayas de tigre. ¿Qué otra cosa iban a ser?",
                answers=(
                    Answer(
                        "Una tela de su puesto, teñida hoy y colgada para que seque.",
                        "Es... es mi seda. La teñí esta tarde. Nunca hubo rayas de nada.",
                        correct=True,
                    ),
                    Answer(
                        "Un trozo de piel que el tigre dejó al rozar con el clavo.",
                        "¡Piel de tigre! ¡Y la tiene usted en la mano!",
                    ),
                    Answer(
                        "La capa del forastero, manchada con sangre de un animal.",
                        "¡Sangre! ¡Ese hombre alimenta a la bestia!",
                    ),
                ),
            ),
        ),
    ),
    SectorId.GOSSIP: Interrogation(
        speaker="El muchacho del callejón",
        questions=(
            Question(
                step_label="Duda de su historia",
                witness_line="¡El mercader gritó que un tigre pasó por aquí! ¡Mire las vasijas y las huellas!",
                answers=(
                    Answer(
                        "Cuando él gritó, ¿qué llegaste a ver tú mismo?",
                        "Ver... nada. Salí y ya estaban las vasijas tiradas y esas huellas.",
                        correct=True,
                    ),
                    Answer(
                        "Cuando él gritó, ¿viste hacia dónde corría la gente?",
                        "¡Todos hacia la plaza! ¡Si todos corren, es por algo!",
                    ),
                    Answer(
                        "Cuando él gritó, ¿quién más vio lo mismo que tú?",
                        "¡Media calle! ¡Y todos lo escucharon igual que yo!",
                    ),
                ),
            ),
            Question(
                step_label="Demuestra qué pasó",
                witness_line="No lo vi... ¿pero las huellas? ¡Algún animal dejó eso!",
                answers=(
                    Answer(
                        "Un perro que vino a comer: un felino esconde las uñas.",
                        "Uñas... como las del perro del carnicero. Me asusté de un perro.",
                        correct=True,
                    ),
                    Answer(
                        "Una cría de tigre, que dejó huellas pequeñas y huesos.",
                        "¿Una cría? ¡Entonces la madre anda cerca!",
                    ),
                    Answer(
                        "Un tigre hambriento, que marcó las uñas al saltar al cuenco.",
                        "¡Hambriento! ¡Y todavía debe tener hambre!",
                    ),
                ),
            ),
        ),
    ),
    SectorId.CONDEMNATION: Interrogation(
        speaker="La magistrada de la plaza",
        questions=(
            Question(
                step_label="Duda de su historia",
                witness_line="¡Ya dos juran que la bestia está aquí! ¡Mire esas garras gigantes en el muro!",
                answers=(
                    Answer(
                        "Esas garras, ¿se mueven solo cuando sopla el viento?",
                        "Ahora que lo dice... van y vienen con cada ráfaga.",
                        correct=True,
                    ),
                    Answer(
                        "Esas garras, ¿se mueven hacia acá o hacia la plaza?",
                        "¡Hacia acá! ¡Viene por nosotros!",
                    ),
                    Answer(
                        "Esas garras, ¿las vieron también los otros dos?",
                        "¡Los dos! ¡Y con usted ya somos cuatro!",
                    ),
                ),
            ),
            Question(
                step_label="Demuestra qué es",
                witness_line="Se mecen, sí... Entonces, ¿qué es lo que se mueve ahí?",
                answers=(
                    Answer(
                        "La rama, que a contraluz dibuja una garra enorme en el muro.",
                        "Una rama... Casi doy la alarma por la sombra de una rama.",
                        correct=True,
                    ),
                    Answer(
                        "Un tigre subido al pino, que asoma la garra junto al farol.",
                        "¡En el pino! ¡Va a saltar sobre nosotros!",
                    ),
                    Answer(
                        "Un guardia que alza su lanza torcida al lado del farol.",
                        "¡Una lanza no tiene garras! ¡No me tome por tonta!",
                    ),
                ),
            ),
        ),
    ),
}
