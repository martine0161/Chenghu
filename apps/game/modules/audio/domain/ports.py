"""Audio domain ports."""

from __future__ import annotations

from typing import Protocol


class AudioPort(Protocol):
    """Port for voiceover cues and reactive tension audio."""

    def play_cue(self, cue_id: str) -> None:
        """Play a voiceover or sound cue if available."""
        ...

    def set_tension(self, voices: int) -> None:
        """Adjust ambient heartbeat/tension level (1 to 3)."""
        ...
