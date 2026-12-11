"""Procedural looping soundscape: market night, plucked strings and a heartbeat."""

from __future__ import annotations

import numpy as np

SAMPLE_RATE = 22050
LOOP_SECONDS = 16.0
# D minor pentatonic, the colour of a guzheng.
_SCALE = (146.83, 174.61, 196.00, 220.00, 261.63, 293.66, 349.23, 392.00)
_MELODY = ((0.0, 5), (1.5, 3), (2.5, 4), (4.0, 2), (6.0, 0), (8.0, 5), (9.0, 6), (10.0, 5), (11.5, 3), (13.5, 1))


def _pluck(freq: float, seconds: float, rng: np.random.Generator) -> np.ndarray:
    """Karplus-Strong string synthesis."""
    period = int(SAMPLE_RATE / freq)
    total = int(SAMPLE_RATE * seconds)
    out = np.empty(total)
    ring = rng.uniform(-1.0, 1.0, period)
    # Smooth the initial burst for a softer, wooden attack.
    ring = (ring + np.roll(ring, 1) + np.roll(ring, 2)) / 3.0
    for start in range(0, total, period):
        end = min(total, start + period)
        out[start:end] = ring[: end - start]
        ring = 0.996 * 0.5 * (ring + np.roll(ring, -1))
    return out * np.linspace(1.0, 0.0, total)


def synthesize_market_loop() -> np.ndarray:
    """Distant crowd murmur, crickets and a sparse melody. Loops seamlessly."""
    rng = np.random.default_rng(11)
    total = int(SAMPLE_RATE * LOOP_SECONDS)
    t = np.arange(total) / SAMPLE_RATE

    # Murmur: band-limited noise, filtered in frequency so the loop has no seam.
    spectrum = np.fft.rfft(rng.normal(0.0, 1.0, total))
    freqs = np.fft.rfftfreq(total, 1.0 / SAMPLE_RATE)
    spectrum *= np.exp(-(((freqs - 330.0) / 190.0) ** 2))
    murmur = np.fft.irfft(spectrum, total)
    murmur /= np.abs(murmur).max()
    swell = 0.65 + 0.35 * np.sin(2.0 * np.pi * t * 3.0 / LOOP_SECONDS) * np.sin(2.0 * np.pi * t * 11.0 / LOOP_SECONDS)

    chirp_gate = (np.sin(2.0 * np.pi * t * 24.0 / LOOP_SECONDS) > 0.93) & (np.sin(2.0 * np.pi * t * 30.0) > 0.3)
    crickets = np.sin(2.0 * np.pi * 4100.0 * t) * chirp_gate

    music = np.zeros(total)
    for start, degree in _MELODY:
        note = _pluck(_SCALE[degree], 2.4, rng)
        index = (np.arange(note.size) + int(start * SAMPLE_RATE)) % total
        music[index] += note

    mix = 0.30 * murmur * swell + 0.018 * crickets + 0.34 * music
    return (np.clip(mix, -1.0, 1.0) * 15000).astype(np.int16)


def synthesize_heartbeat_loop(voices: int) -> np.ndarray:
    """One lub-dub cycle; the third voice makes the heart race."""
    bpm = 132.0 if voices >= 3 else 80.0
    total = int(SAMPLE_RATE * 60.0 / bpm)
    t = np.arange(total) / SAMPLE_RATE
    wave = np.zeros(total)
    for offset, strength in ((0.0, 1.0), (0.17, 0.65)):
        local = np.clip(t - offset, 0.0, None)
        wave += strength * np.sin(2.0 * np.pi * 52.0 * local) * np.exp(-18.0 * local) * (t >= offset)
    return (np.clip(wave, -1.0, 1.0) * 22000).astype(np.int16)


def synthesize_footstep() -> np.ndarray:
    """Soft shoe on wet cobblestone."""
    rng = np.random.default_rng(5)
    total = int(SAMPLE_RATE * 0.11)
    t = np.arange(total) / SAMPLE_RATE
    noise = np.convolve(rng.uniform(-1.0, 1.0, total), np.ones(9) / 9.0, mode="same")
    thud = np.sin(2.0 * np.pi * 85.0 * t)
    wave = (1.6 * noise + 0.5 * thud) * np.exp(-42.0 * t)
    return (np.clip(wave, -1.0, 1.0) * 9000).astype(np.int16)


def synthesize_rain_loop(seconds: float = 4.0) -> np.ndarray:
    """Soft, continuous rain with subtle intensity swell."""
    rng = np.random.default_rng(17)
    total = int(SAMPLE_RATE * seconds)
    t = np.arange(total) / SAMPLE_RATE
    raw = rng.uniform(-1.0, 1.0, total)
    # Gentle low-pass + high-pass feel: smooth out harshness while keeping rain hiss.
    soft = np.convolve(raw, np.ones(7) / 7.0, mode="same")
    swell = 0.85 + 0.15 * np.sin(2.0 * np.pi * (t / seconds))
    wave = soft * swell * 0.38
    return (np.clip(wave, -1.0, 1.0) * 12000).astype(np.int16)


def synthesize_screamer() -> np.ndarray:
    """Sudden, frightening tiger roar + dissonant sting for defeat."""
    rng = np.random.default_rng(99)
    total = int(SAMPLE_RATE * 1.1)
    t = np.arange(total) / SAMPLE_RATE
    # Growl + shriek sweep
    roar_freq = 140.0 * np.exp(-1.4 * t) + 65.0
    growl = np.sin(2.0 * np.pi * roar_freq * t)
    sting = np.sin(2.0 * np.pi * 580.0 * t) * 0.35 + np.sin(2.0 * np.pi * 615.0 * t) * 0.35
    noise = np.convolve(rng.uniform(-1.0, 1.0, total), np.ones(5) / 5.0, mode="same")
    env = np.minimum(1.0, t / 0.025) * np.exp(-2.6 * t)
    wave = (0.75 * growl + 0.65 * noise + 0.45 * sting) * env
    return (np.clip(wave, -1.0, 1.0) * 26000).astype(np.int16)
