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
                        "¿Las rayas eran más anaranjadas o más negras con esa luz?",
                        "¡Qué importa el color! ¡Eran rayas de tigre, y punto!",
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
                        "Una tela suya recién teñida, que quedó colgando.",
                        "Es... es mi seda. La teñí esta tarde. Nunca hubo rayas de nada.",
                        correct=True,
                    ),
                    Answer(
                        "Los sacos del forastero, llenos de especias rojas.",
                        "¿Especias a rayas? ¡Se está burlando! ¡Era la bestia!",
                    ),
                    Answer(
                        "El lomo de un perro grande, dormido junto al carro.",
                        "¡Ningún perro es naranja! ¡Usted la está encubriendo!",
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
                        "Cuando él gritó, ¿hacia dónde corrió la gente?",
                        "¡Todos hacia la plaza! ¡Si todos corren, es por algo!",
                    ),
                    Answer(
                        "Cuando él gritó, ¿quién más estaba contigo?",
                        "¡Media calle! ¡Y todos lo escucharon igual que yo!",
                    ),
                ),
            ),
            Question(
                step_label="Demuestra qué pasó",
                witness_line="No lo vi... ¿pero las huellas? ¡Algún animal dejó eso!",
                answers=(
                    Answer(
                        "Las uñas se ven marcadas, y un felino las guarda.",
                        "Uñas... como las del perro del carnicero. Me asusté de un perro.",
                        correct=True,
                    ),
                    Answer(
                        "Son muy pequeñas: apenas sería una cría de tigre.",
                        "¿Una cría? ¡Entonces la madre anda cerca!",
                    ),
                    Answer(
                        "Van hacia las vasijas, que ya estaban rajadas.",
                        "¡Las rajó al pasar! ¡Usted mismo lo está diciendo!",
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
                        "Esas garras, ¿se mueven cuando sopla el viento?",
                        "Ahora que lo dice... van y vienen con cada ráfaga.",
                        correct=True,
                    ),
                    Answer(
                        "Esas garras, ¿llegan más arriba que la puerta?",
                        "¡Mucho más! ¡Imagine el tamaño del animal!",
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
                        "El pino que tapa la llama cada vez que sopla.",
                        "Una rama... Casi doy la alarma por la sombra de una rama.",
                        correct=True,
                    ),
                    Answer(
                        "La lanza de un guardia, apoyada junto al farol.",
                        "¡Una lanza no tiene garras! ¡No me tome por tonta!",
                    ),
                    Answer(
                        "El humo de un puesto, al pasar frente al farol.",
                        "¿Humo con garras? ¡Está ahí y viene por nosotros!",
                    ),
                ),
            ),
        ),
    ),
}
