"""PyGame mixer audio adapter with procedural heartbeat fallback."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pygame

from ..domain.ports import AudioPort


class NullAudioAdapter(AudioPort):
    """Silent adapter for headless tests."""

    def __init__(self) -> None:
        self.cues_played: list[str] = []
        self.tension: int = 1

    def play_cue(self, cue_id: str) -> None:
        self.cues_played.append(cue_id)

    def set_tension(self, voices: int) -> None:
        self.tension = voices


class PygameAudioAdapter(AudioPort):
    """Plays .ogg voice cues from assets/audio and procedural tension cues."""

    def __init__(self, audio_dir: Path | None = None) -> None:
        self._dir = audio_dir or (Path(__file__).resolve().parents[3] / "assets" / "audio")
        self._enabled = False
        self._tension_sound: pygame.mixer.Sound | None = None
        self._current_voices = 1
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self._enabled = True
            self._tension_sound = self._build_heartbeat_sound()
        except pygame.error:
            self._enabled = False

    def play_cue(self, cue_id: str) -> None:
        if not self._enabled:
            return
        path = self._dir / f"{cue_id}.ogg"
        if path.exists():
            try:
                pygame.mixer.Sound(str(path)).play()
            except pygame.error:
                pass

    def set_tension(self, voices: int) -> None:
        self._current_voices = voices
        if not self._enabled or self._tension_sound is None:
            return
        if voices >= 2:
            self._tension_sound.set_volume(0.25 if voices == 2 else 0.5)
            self._tension_sound.play()

    @staticmethod
    def _build_heartbeat_sound() -> pygame.mixer.Sound:
        sr = 22050
        t = np.linspace(0, 0.25, int(sr * 0.25), False)
        wave = np.sin(2 * np.pi * 55.0 * t) * np.exp(-12.0 * t)
        pcm = (wave * 16000).astype(np.int16)
        return pygame.sndarray.make_sound(pcm)
