"""What the narrator says when a match ends: your result, the origin and the lesson."""

from __future__ import annotations

from .models import GameOutcome

ORIGIN = (
    "Hace más de dos mil años, un consejero preguntó al rey de Wei: "
    "si una persona dice que hay un tigre en el mercado, ¿le creería? "
    "No, dijo el rey. ¿Y si lo dicen tres? Entonces sí."
)

# (what happened to you, what to take with you)
_STORIES = {
    "victory_full": (
        "Lo lograste. Miraste los hechos, y el tigre nunca llegó a existir.",
        "Hoy hiciste lo que el rey no hizo: preguntar quién lo vio de verdad.",
    ),
    "victory_bitter": (
        "Ganaste, pero a medias. Encontraste la verdad cuando algunos ya creían la mentira.",
        "Desmentir cuesta más que creer. La próxima vez, comprueba antes de que el rumor crezca.",
    ),
    "victory_escape": (
        "Escapaste. El tigre llegó a ser real, pero la verdad que mostraste te abrió la salida.",
        "Cuando muchos repiten una mentira, cuesta detenerla. No seas uno de ellos.",
    ),
    "defeat_caught": (
        "El tigre te ganó. Nadie lo había visto, pero tres voces bastaron para crearlo.",
        "Antes de repetir algo, pregunta quién lo vio de verdad.",
    ),
    "defeat_lie": (
        "Saliste con vida, pero la mentira se quedó. Nadie en el mercado supo la verdad.",
        "Escapar no basta: si nadie la desmiente, la mentira sigue caminando.",
    ),
    "defeat_timeout": (
        "Se acabó el tiempo. Mientras nadie comprobaba nada, el miedo cerró el mercado.",
        "Un rumor no espera. Quien comprueba a tiempo, lo detiene.",
    ),
}

ENDING_NARRATIONS = {
    key: f"{happened} {ORIGIN} {lesson}" for key, (happened, lesson) in _STORIES.items()
}


def ending_story(outcome: GameOutcome, *, escaped: bool) -> str:
    """The narration key of an ending. Escaping the tiger tells a different story."""
    if escaped:
        return "victory_escape" if outcome == GameOutcome.VICTORY_BITTER else "defeat_lie"
    return outcome.value
