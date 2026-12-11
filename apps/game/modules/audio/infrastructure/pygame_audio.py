"""PyGame mixer audio adapter with procedural SFX & heartbeat synthesis fallback."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pygame

from ..domain.ports import AudioPort
from .ambience import (
    synthesize_footstep,
    synthesize_heartbeat_loop,
    synthesize_market_loop,
    synthesize_rain_loop,
    synthesize_screamer,
)

AMBIENCE_CHANNEL = 0
HEARTBEAT_CHANNEL = 1
VOICE_CHANNEL = 2
RAIN_CHANNEL = 3

SAMPLE_RATE = 22050


def synthesize_cue_pcm(cue_id: str, sample_rate: int = SAMPLE_RATE) -> np.ndarray:
    """Synthesize a lightweight mono int16 PCM waveform for any Story Mode cue."""
    if cue_id == "footstep":
        return synthesize_footstep()
    if cue_id == "fear_vision_on":
        t = np.linspace(0.0, 0.30, int(sample_rate * 0.30), False)
        freq = np.linspace(240.0, 520.0, t.size)
        wave = np.sin(2.0 * np.pi * freq * t) * np.exp(-5.0 * t)
    elif cue_id == "fear_vision_off":
        t = np.linspace(0.0, 0.22, int(sample_rate * 0.22), False)
        freq = np.linspace(440.0, 190.0, t.size)
        wave = np.sin(2.0 * np.pi * freq * t) * np.exp(-7.0 * t)
    elif cue_id.startswith("tune_"):
        # The angle meter: the closer, the higher.
        pitch = {"tune_1": 523.3, "tune_2": 659.3, "tune_3": 880.0}.get(cue_id, 523.3)
        t = np.linspace(0.0, 0.12, int(sample_rate * 0.12), False)
        wave = 0.7 * np.sin(2.0 * np.pi * pitch * t) * np.exp(-14.0 * t)
    elif cue_id == "angle_locked":
        t = np.linspace(0.0, 0.70, int(sample_rate * 0.70), False)
        wave = sum(
            0.33 * np.sin(2.0 * np.pi * pitch * t) * (t >= start) * np.exp(-4.0 * np.maximum(t - start, 0))
            for pitch, start in ((659.3, 0.0), (830.6, 0.09), (1318.5, 0.18))
        )
    elif cue_id == "clue_found":
        t = np.linspace(0.0, 0.28, int(sample_rate * 0.28), False)
        wave = (
            0.6 * np.sin(2.0 * np.pi * 587.3 * t) + 0.4 * np.sin(2.0 * np.pi * 880.0 * t)
        ) * np.exp(-6.0 * t)
    elif cue_id.startswith("debunk_") or cue_id == "ending_victory_full":
        t = np.linspace(0.0, 0.45, int(sample_rate * 0.45), False)
        wave = (
            0.4 * np.sin(2.0 * np.pi * 440.0 * t)
            + 0.35 * np.sin(2.0 * np.pi * 554.4 * t)
            + 0.25 * np.sin(2.0 * np.pi * 659.3 * t)
        ) * np.exp(-3.5 * t)
    elif cue_id == "tiger_roar" or cue_id == "ending_defeat_caught":
        t = np.linspace(0.0, 0.65, int(sample_rate * 0.65), False)
        rng = np.random.default_rng(seed=33)
        growl = np.sin(2.0 * np.pi * np.linspace(110.0, 52.0, t.size) * t)
        noise = rng.uniform(-0.35, 0.35, t.size)
        wave = np.clip(0.75 * growl + noise, -1.0, 1.0) * np.exp(-2.4 * t)
    elif cue_id in ("tiger_shadow", "rumor_grows", "ending_victory_bitter"):
        t = np.linspace(0.0, 0.40, int(sample_rate * 0.40), False)
        wave = (
            0.55 * np.sin(2.0 * np.pi * 130.8 * t) + 0.45 * np.sin(2.0 * np.pi * 185.0 * t)
        ) * np.exp(-4.0 * t)
    elif cue_id == "ending_defeat_timeout":
        t = np.linspace(0.0, 0.55, int(sample_rate * 0.55), False)
        wave = (
            0.6 * np.sin(2.0 * np.pi * 220.0 * t) + 0.4 * np.sin(2.0 * np.pi * 207.6 * t)
        ) * np.exp(-3.0 * t)
    else:
        # Awakening, witness dialogue prompt, or generic soft chime
        t = np.linspace(0.0, 0.20, int(sample_rate * 0.20), False)
        wave = np.sin(2.0 * np.pi * 330.0 * t) * np.exp(-8.0 * t)
    return (np.clip(wave, -1.0, 1.0) * 14000).astype(np.int16)


def adapt_pcm_for_channels(pcm: np.ndarray, channels: int) -> np.ndarray:
    """Adapt mono 1D int16 PCM array to match stereo/multi-channel mixer."""
    if channels <= 1 or pcm.ndim > 1:
        return pcm
    return np.column_stack([pcm] * channels)


class NullAudioAdapter(AudioPort):
    """Silent adapter for headless tests."""

    def __init__(self) -> None:
        self.cues_played: list[str] = []
        self.tension: int = 1
        self.ambience_on = False
        self.paused = False

    def start_ambience(self) -> None:
        self.ambience_on = True

    def set_paused(self, paused: bool) -> None:
        self.paused = paused

    def play_cue(self, cue_id: str) -> None:
        self.cues_played.append(cue_id)

    def set_tension(self, voices: int) -> None:
        self.tension = voices

    def is_voice_playing(self) -> bool:
        return False


# These follow another line and must not cut it in the middle.
WAITS_ITS_TURN = ("ending_", "thought_angle_", "thought_truth_")


class PygameAudioAdapter(AudioPort):
    """Plays .ogg voice cues from assets/audio with procedural SFX fallback."""

    def __init__(self, audio_dir: Path | None = None) -> None:
        self._dir = audio_dir or (Path(__file__).resolve().parents[3] / "assets" / "audio")
        self._enabled = False
        self._ambience: pygame.mixer.Sound | None = None
        self._rain: pygame.mixer.Sound | None = None
        self._heartbeats: dict[int, pygame.mixer.Sound] = {}
        self._cue_cache: dict[str, pygame.mixer.Sound] = {}
        self._voice_cues: set[str] = set()
        self._current_voices = 1
        try:
            current = pygame.mixer.get_init()
            if current and current[0] != SAMPLE_RATE:
                # pygame.init() opens the mixer at 44.1 kHz, which would play the
                # synthesized sounds twice as fast and an octave higher.
                pygame.mixer.quit()
                current = None
            if not current:
                pygame.mixer.init(
                    frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512, allowedchanges=0
                )
            # The loops and the voice own a channel each, so effects never cut them.
            pygame.mixer.set_reserved(4)
            self._ambience = self._pcm_to_sound(synthesize_market_loop())
            self._rain = self._pcm_to_sound(synthesize_rain_loop())
            self._heartbeats = {
                level: self._pcm_to_sound(synthesize_heartbeat_loop(level)) for level in (2, 3)
            }
            self._enabled = True
        except pygame.error:
            self._enabled = False

    def play_cue(self, cue_id: str) -> None:
        if not self._enabled:
            return
        try:
            sound = self._cue_cache.get(cue_id) or self._load_cue(cue_id)
            if cue_id == "screamer":
                pygame.mixer.Channel(AMBIENCE_CHANNEL).fadeout(120)
                pygame.mixer.Channel(HEARTBEAT_CHANNEL).fadeout(120)
                pygame.mixer.Channel(RAIN_CHANNEL).fadeout(120)
                # On the voice channel, so the ending narration queues behind it.
                pygame.mixer.Channel(VOICE_CHANNEL).play(sound)
                return
            if cue_id in self._voice_cues:
                # One voice at a time. The ending and the follow-up thoughts wait
                # for the last line to finish; any other line replaces it.
                channel = pygame.mixer.Channel(VOICE_CHANNEL)
                if cue_id.startswith(WAITS_ITS_TURN) and channel.get_busy():
                    channel.queue(sound)
                else:
                    channel.play(sound)
            else:
                sound.play()
        except pygame.error:
            pass

    def _load_cue(self, cue_id: str) -> pygame.mixer.Sound:
        audio_path = next(
            (p for ext in (".ogg", ".mp3") if (p := self._dir / f"{cue_id}{ext}").exists()),
            None,
        )
        if audio_path is not None:
            sound = pygame.mixer.Sound(str(audio_path))
            sound.set_volume(0.85)
            self._voice_cues.add(cue_id)
        elif cue_id == "screamer":
            sound = self._pcm_to_sound(synthesize_screamer())
            sound.set_volume(0.95)
        else:
            sound = self._pcm_to_sound(synthesize_cue_pcm(cue_id))
            sound.set_volume(0.45)
        self._cue_cache[cue_id] = sound
        return sound

    def is_voice_playing(self) -> bool:
        return self._enabled and pygame.mixer.Channel(VOICE_CHANNEL).get_busy()

    def start_ambience(self) -> None:
        if not self._enabled or self._ambience is None:
            return
        pygame.mixer.stop()
        channel = pygame.mixer.Channel(AMBIENCE_CHANNEL)
        channel.set_volume(0.50)
        channel.play(self._ambience, loops=-1, fade_ms=1500)
        if self._rain is not None:
            rain_ch = pygame.mixer.Channel(RAIN_CHANNEL)
            rain_ch.set_volume(0.07)  # barely there, under the market and the voices
            rain_ch.play(self._rain, loops=-1, fade_ms=1800)

    def set_tension(self, voices: int) -> None:
        self._current_voices = voices
        if not self._enabled:
            return
        channel = pygame.mixer.Channel(HEARTBEAT_CHANNEL)
        heartbeat = self._heartbeats.get(min(voices, 3))
        if heartbeat is None:
            channel.stop()
            pygame.mixer.Channel(AMBIENCE_CHANNEL).set_volume(0.55)
            return
        channel.set_volume(0.40 if voices == 2 else 0.75)
        channel.play(heartbeat, loops=-1)
        # The market hushes as fear takes over.
        pygame.mixer.Channel(AMBIENCE_CHANNEL).set_volume(0.35 if voices == 2 else 0.15)

    def set_paused(self, paused: bool) -> None:
        if not self._enabled:
            return
        if paused:
            pygame.mixer.pause()
        else:
            pygame.mixer.unpause()

    @staticmethod
    def _pcm_to_sound(pcm: np.ndarray) -> pygame.mixer.Sound:
        mixer_cfg = pygame.mixer.get_init()
        channels = mixer_cfg[2] if mixer_cfg is not None else 1
        return pygame.sndarray.make_sound(adapt_pcm_for_channels(pcm, channels))
