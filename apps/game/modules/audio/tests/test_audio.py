"""Unit tests for procedural SFX synthesis and NullAudioAdapter."""

import numpy as np
from modules.audio.infrastructure.pygame_audio import adapt_pcm_for_channels, synthesize_cue_pcm
from modules.audio.public import NullAudioAdapter


def test_synthesize_cue_pcm_produces_valid_int16_waveforms() -> None:
    cues = (
        "awakening_friend",
        "fear_vision_on",
        "fear_vision_off",
        "clue_found",
        "debunk_prejudice",
        "tiger_shadow",
        "tiger_roar",
        "ending_victory_full",
        "ending_victory_bitter",
        "ending_defeat_caught",
        "ending_defeat_timeout",
    )
    for cue in cues:
        pcm = synthesize_cue_pcm(cue)
        assert pcm.dtype == np.int16
        assert pcm.size > 1000
        assert int(np.max(np.abs(pcm))) > 0


def test_null_audio_adapter_records_cues_and_tension() -> None:
    audio = NullAudioAdapter()
    audio.play_cue("tiger_roar")
    audio.set_tension(3)
    assert audio.cues_played == ["tiger_roar"]
    assert audio.tension == 3


def test_adapt_pcm_for_stereo_mixer_returns_2d_array() -> None:
    mono = synthesize_cue_pcm("clue_found")
    assert adapt_pcm_for_channels(mono, 1).ndim == 1
    stereo = adapt_pcm_for_channels(mono, 2)
    assert stereo.shape == (mono.size, 2)
    assert np.array_equal(stereo[:, 0], mono)
    assert np.array_equal(stereo[:, 1], mono)
