"""Record every spoken line with edge-tts: `uv run python scripts/generate_voices.py`.

The text comes from the game script, so run this again after editing a line.
Needs network access; the game itself plays the saved files offline.
"""

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "game"))

import edge_tts
from modules.rumor.public import ENDING_NARRATIONS, SectorId, spoken_lines, voice_lines
from modules.world.public import neighbour_voice_lines
from session import FRIEND_GREETING

AUDIO_DIR = ROOT / "apps" / "game" / "assets" / "audio"

# One recognisable voice per witness: (voice, rate, pitch).
VOICES = {
    SectorId.PREJUDICE: ("es-MX-DaliaNeural", "+8%", "+10Hz"),
    SectorId.GOSSIP: ("es-MX-JorgeNeural", "+14%", "+35Hz"),
    SectorId.CONDEMNATION: ("es-PE-CamilaNeural", "+0%", "-18Hz"),
}


FRIEND_VOICE = ("es-PE-AlexNeural", "+6%", "+0Hz")


NARRATOR_VOICE = ("es-US-AlonsoNeural", "+0%", "-2Hz")


# The two kinds of neighbour in the street.
NEIGHBOUR_VOICES = (
    ("es-CO-GonzaloNeural", "+6%", "+0Hz"),
    ("es-CO-SalomeNeural", "+6%", "+0Hz"),
)


# The player thinking aloud: one voice for everything that is only read.
INNER_VOICE = ("es-ES-AlvaroNeural", "+10%", "-4Hz")


async def record(cue_id: str, text: str, voice: tuple[str, str, str]) -> None:
    name, rate, pitch = voice
    target = AUDIO_DIR / f"{cue_id}.mp3"
    await edge_tts.Communicate(text, name, rate=rate, pitch=pitch).save(str(target))
    print(target.name)


async def main() -> None:
    await record("awakening_friend", FRIEND_GREETING, FRIEND_VOICE)
    for story, text in ENDING_NARRATIONS.items():
        await record(f"ending_{story}", text, NARRATOR_VOICE)
    for cue_id, variant, text in neighbour_voice_lines():
        await record(cue_id, text, NEIGHBOUR_VOICES[variant])
    for cue_id, text in spoken_lines().items():
        await record(cue_id, text, INNER_VOICE)
    for line in voice_lines():
        await record(line.cue_id, line.text, VOICES[line.sector_id])


if __name__ == "__main__":
    asyncio.run(main())
