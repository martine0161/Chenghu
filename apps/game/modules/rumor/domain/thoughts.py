"""The player's inner voice: everything that would otherwise only be read."""

from __future__ import annotations

from .models import SectorId, default_sectors

# Said when the player stands where the witness stood, and when the picture breaks.
SEEING: dict[SectorId, str] = {
    SectorId.PREJUDICE: "No puede ser... ahí hay un tigre. A ver si me muevo.",
    SectorId.GOSSIP: "Un tigre agazapado... Desde aquí se ve clarísimo.",
    SectorId.CONDEMNATION: "¡Una garra enorme! Eso fue lo que vio.",
}
BROKEN: dict[SectorId, str] = {
    SectorId.PREJUDICE: "Eran pedazos sueltos. Solo desde ahí parecían un tigre.",
    SectorId.GOSSIP: "Se deshizo. No hay ningún animal, solo cosas separadas.",
    SectorId.CONDEMNATION: "Desde el costado no hay garra. El ojo completó lo que faltaba.",
}


def decoy_thought(text: str) -> str:
    return f"{text} Esto no explica el rumor."


def spoken_lines() -> dict[str, str]:
    """Every recording of the inner voice, by cue."""
    lines = {
        "guide_start": "Voy a escuchar a la vendedora de sedas.",
        "thought_need_proof": "Antes de discutirlo, necesito una prueba.",
    }
    for sector_id, sector in default_sectors().items():
        lines[f"thought_clue_{sector_id.value}"] = sector.clue_text
        lines[f"thought_decoy_{sector_id.value}"] = decoy_thought(sector.decoy_text)
        lines[f"thought_see_{sector_id.value}"] = SEEING[sector_id]
        lines[f"thought_broke_{sector_id.value}"] = BROKEN[sector_id]
    return lines
