"""The player's inner voice: everything that would otherwise only be read."""

from __future__ import annotations

from .models import SectorId, default_sectors

# After examining a proof: it only makes sense from the right angle.
WONDERING: dict[SectorId, str] = {
    SectorId.PREJUDICE: "Si miro esta tela desde el ángulo justo, sabré qué vio ella.",
    SectorId.GOSSIP: "Desde cierto ángulo, estas huellas me dirán quién pasó.",
    SectorId.CONDEMNATION: "Si encuentro el ángulo, veré qué dibuja esta rama en la pared.",
}
# The pieces lock: this is what the witness saw.
SEEING: dict[SectorId, str] = {
    SectorId.PREJUDICE: "¡Ahí está! ¡Un tigre asomado detrás de la tela!",
    SectorId.GOSSIP: "¡Un tigre, caminando sobre las huellas!",
    SectorId.CONDEMNATION: "¡Un tigre arañando la pared!",
}
# The same pieces rearrange into what was really there.
TRUTH: dict[SectorId, str] = {
    SectorId.PREJUDICE: "No... es seda recién teñida, colgada de un clavo.",
    SectorId.GOSSIP: "No era un tigre. Era un perro buscando huesos.",
    SectorId.CONDEMNATION: "Es solo una rama de pino delante de la llama.",
}
NEED_PROOF = "Antes de discutirlo, necesito una prueba."
NEED_ANGLE = "Primero quiero entender qué vio. Me falta encontrar el ángulo."


# What the player tells themselves once the proof makes sense: where to go back.
RETURNING: dict[SectorId, str] = {
    SectorId.PREJUDICE: "Ya tengo la prueba. Vuelvo con la vendedora de sedas.",
    SectorId.GOSSIP: "Esto lo explica todo. Regreso con el muchacho del callejón.",
    SectorId.CONDEMNATION: "Ahora sí. Vuelvo con la magistrada de la plaza.",
}


def decoy_thought(text: str) -> str:
    return f"{text} Esto no explica el rumor."


def spoken_lines() -> dict[str, str]:
    """Every recording of the inner voice, by cue."""
    lines = {
        "guide_start": "Voy a escuchar a la vendedora de sedas.",
        "thought_need_proof": NEED_PROOF,
        "thought_need_angle": NEED_ANGLE,
    }
    for sector_id, sector in default_sectors().items():
        lines[f"thought_clue_{sector_id.value}"] = sector.clue_text
        lines[f"thought_decoy_{sector_id.value}"] = decoy_thought(sector.decoy_text)
        lines[f"thought_angle_{sector_id.value}"] = WONDERING[sector_id]
        lines[f"thought_see_{sector_id.value}"] = SEEING[sector_id]
        lines[f"thought_truth_{sector_id.value}"] = TRUTH[sector_id]
        lines[f"thought_return_{sector_id.value}"] = RETURNING[sector_id]
    return lines
