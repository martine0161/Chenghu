"""Public API for the rumor module."""

from .application.service import RumorService, RumorSnapshot
from .domain.events import BeliefEscalated, MatchEnded, SectorDebunked, TigerMaterialized
from .domain.interrogation import (
    INTERROGATIONS,
    SILENCE_REACTION,
    STEP_HINTS,
    Answer,
    Interrogation,
    Question,
    VoiceLine,
    reply_cue,
    voice_lines,
)
from .domain.models import GameOutcome, SectorId, SectorInfo, SectorState
from .domain.narration import ENDING_NARRATIONS, ending_story

__all__ = [
    "ENDING_NARRATIONS",
    "INTERROGATIONS",
    "SILENCE_REACTION",
    "STEP_HINTS",
    "Answer",
    "BeliefEscalated",
    "GameOutcome",
    "Interrogation",
    "MatchEnded",
    "Question",
    "RumorService",
    "RumorSnapshot",
    "SectorDebunked",
    "SectorId",
    "SectorInfo",
    "SectorState",
    "TigerMaterialized",
    "VoiceLine",
    "ending_story",
    "reply_cue",
    "voice_lines",
]
