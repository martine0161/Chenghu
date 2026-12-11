"""Record every witness line with edge-tts: `uv run python scripts/generate_voices.py`.

The text comes from the game script, so run this again after editing a line.
Needs network access; the game itself plays the saved files offline.
"""

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "game"))

import edge_tts
from modules.rumor.public import SectorId, voice_lines

AUDIO_DIR = ROOT / "apps" / "game" / "assets" / "audio"

# One recognisable voice per witness: (voice, rate, pitch).
VOICES = {
    SectorId.PREJUDICE: ("es-MX-DaliaNeural", "+8%", "+10Hz"),
    SectorId.GOSSIP: ("es-MX-JorgeNeural", "+14%", "+35Hz"),
    SectorId.CONDEMNATION: ("es-PE-CamilaNeural", "+0%", "-18Hz"),
}


async def main() -> None:
    for line in voice_lines():
        voice, rate, pitch = VOICES[line.sector_id]
        target = AUDIO_DIR / f"{line.cue_id}.mp3"
        await edge_tts.Communicate(line.text, voice, rate=rate, pitch=pitch).save(str(target))
        print(target.name)


if __name__ == "__main__":
    asyncio.run(main())
