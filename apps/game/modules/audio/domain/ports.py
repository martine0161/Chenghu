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

    def start_ambience(self) -> None:
        """Start the looping market soundscape from a calm state."""
        ...

    def set_paused(self, paused: bool) -> None:
        """Freeze or resume every sound."""
        ...

    def is_voice_playing(self) -> bool:
        """Whether a spoken line is still being heard."""
        ...
