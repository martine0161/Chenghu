# Game Design Document (GDD) — Chenghu

- **Status:** Accepted, matches the game on `main`
- **Genre:** 3D first-person narrative investigation with a final chase
- **Platform:** Desktop (`pygame-ce` + `ModernGL`), with an optional web portal (`apps/web`)
- **Playtime:** 2 to 4 minutes for a first match; hard cap of 5:00, chase included

## High Concept

**Chenghu** turns the proverb *"Three people make a tiger"* (*Sān rén chéng hǔ*,
三人成虎) into a game. If one person says there is a tiger in the market, nobody
believes it. If three say it, everybody does. Here the third voice also makes the
tiger real.

The player is the only one who checks facts.

## What the Player Is Told

The title screen (and the pause menu) states, in Spanish:

| Heading | Content |
|---------|---------|
| La historia | A rumor says there is a tiger; nobody has seen it. The proverb, spelled out. |
| Tu misión | Debunk 3 witnesses within 5 minutes: hear them, examine their proof, find the angle where it makes sense, then answer 2 questions. |
| Ganas | Debunk all 3, or escape after debunking at least 1. |
| Pierdes | Time runs out, or the rumor grows until it catches you. |

During the match the HUD shows the clock, the number of witnesses debunked, a
three-slot meter of convinced people (`PERSONAS CONVENCIDAS`) and the current step
(`Paso 1 de 4` hear the witness, `Paso 2 de 4` find the proof, `Paso 3 de 4`
find the angle, `Paso 4 de 4` debunk them) with a direction arrow and distance. A proof already in hand takes priority over the story order.
Examining a proof shows a drawing of it for 7 seconds, or until the player walks
away. Other messages leave the screen after 8 seconds.

## Flow

1. **Awakening.** The camera starts low and blurred. A friend speaks; the player
   looks at them and presses `E`.
2. **Three scenes** along the market:

| Scene | Witness | Real proof | Decoy | What the witness fears |
|-------|---------|------------|-------|------------------------|
| Silk stall (prejudice) | The silk seller | A striped strip on a nail that stains the fingers (her own dyed silk) | The foreigner's bag | Orange and black stripes |
| Jar alley (gossip) | The boy in the alley | Paw prints with claw marks | A cracked jar | A merchant's shout |
| Plaza (condemnation) | The magistrate | A pine branch before a flame | A fallen spear | Giant claws swaying on a wall |

3. **Ending**, with an explanation of why it happened.

The scenes are solved in order. Anything belonging to a later scene says whom to
debunk first. Calming a witness says how many are left, and calming the last one
announces the win.

The three witnesses stand at alternating sides of the street. The player meets
each one first and finds their proof further on, across the street.

## Find The Angle

Examining a proof is not enough: it only makes sense from one angle. Loose shards
float around the real object and a meter (`ENCAJE`) shows how close the player is,
with a beep that rises as they approach. Holding the right spot and heading for
0.8 s locks the shards, and the object completes the tiger the witness saw: each
witness saw something real, and fear added the rest. Then the added part goes away
or turns into the truth:

| Scene | The real object is | The tiger | The truth |
|-------|--------------------|-----------|-----------|
| Silk stall | The hanging cloth: its chest | A tiger sitting behind its own stripes | The added shards fall; only dyed silk is left |
| Jar alley | The four prints: its paws | A tiger standing with one paw on each print | A little dog on the same prints |
| Plaza | The claw shadow on the wall: its raised paw | A shadow tiger reared up, scratching | Rays of light join each claw to a twig of the pine branch |

The witness cannot be questioned until the player has seen this. Nobody is left
stuck: after 20 seconds footprints on the ground show where to stand. There is no
penalty for searching, and the player cannot move during the 6.5 s reveal.

Technically this is forced perspective (anamorphosis). The picture is measured on
the real object as seen from the right spot (`illusion_art.py`), cut into
triangles, and each one is pushed along the line from the viewer's eye and scaled
by the same factor, so they only line up from that eye (`illusion.py`).

## Inner Voice

The player's own voice reads what would otherwise only be text: examined proofs
and decoys, the idea of looking for the angle, and what they think when the tiger
appears and when it turns into the truth.

## Investigation

**Fear Vision** (`F` or right click) shows the auras of frightened people and
makes the real proof glow. The proof must be examined (`E`) and understood from its angle before the witness
can be questioned; talking earlier never punishes.

## Interrogation

Two questions per witness, three answers each, shuffled, 30 seconds per question:

1. **Doubt the story:** pick the question that separates what was seen from what
   was assumed.
2. **Show what it was:** pick the explanation the proof supports.

Answers are a few words long (32 characters at most), so a question is read at a
glance. The three answers share the same grammatical form and a similar length. Clues
describe what is seen without stating the conclusion, and wrong answers reuse
their words, so neither length nor word matching finds the right one (enforced by
`test_interrogation.py`).

Each witness is recognisable at a glance: the silk seller wears a rose robe and
headscarf, the boy blue clothes and a straw hat, the magistrate a purple robe
and a winged official cap.

| Event | Effect |
|-------|--------|
| Both questions right | The witness calms down |
| First wrong answer or 30 s silence of the match | A warning only (*«¡Cuidado! La gente empieza a murmurar»*) |
| Later wrong answer or silence | +1 rumor voice, at most once per witness; a hint appears, the wrong answer disappears and the conversation goes on |
| 180 s without calming anyone | +1 rumor voice |

The interrogation keeps the proof found on screen. Answers are picked with `1`,
`2` or `3` (number row or keypad), and keys are ignored for one second after a
pick so a double press cannot choose blind. Switching to another window pauses
the match.

The rumor starts with 1 believer of 3. Each witness can convince only one more,
so the tiger needs mistakes with two different witnesses (or one witness and
three idle minutes). The first witness alone can never release it. `E` or `ESC`
closes the drawing of a proof, and it can be opened again.

In each match the right answer sits twice on each key and never twice in a row.
A witness calls out only when the player is within 5 m. Neighbours speak aloud
only when the player presses `E` next to them.

The exit is a gate in the city wall at the north end of the street. Its two
wooden doors stay closed until the chase, swing open after a few seconds, and an
escape is filmed going through them to the road outside.
`F11` switches between the window and fullscreen.
Each new one is announced (*«Ahora DOS personas aseguran que hay un tigre»*,
then *«TRES personas lo aseguran: ¡el tigre es real!»*). The game says who
believes, never what comes next, so the tiger is still a surprise. After the
first new believer a dark shadow of a tiger lurks beside the plaza.

## The Chase

At 3 voices the tiger appears 9 m south of the player (away from the gate) and
roars for 1.5 s. The camera looks at it, then turns to the exit, and the story
characters leave the stage so nothing blocks the view.

| Rule | Value |
|------|-------|
| Exit gate opens after | 8 s |
| Chase time limit | 14 s, or less if the match clock has less |
| Sprint (`Shift`) | 3 s of stamina, 4 s to recharge |
| Pounce warning («¡ESQUIVA!») | 0.75 s |
| How to dodge | Step sideways with `A` or `D` |

The tiger can only catch the player by pouncing, so running alone is not enough.
Simulated escape rate: 0% without dodging, about 66% with reaction times of
0.3–0.65 s, about 6% with 0.5–0.9 s.

## Endings

| Ending | Condition | Presentation |
|--------|-----------|--------------|
| Full victory | All 3 calmed without the rumor growing | Dawn light, walking out |
| Bitter victory | All 3 calmed after the rumor grew, or escaping with at least 1 calmed | Dawn light, walking out |
| Defeat: tiger | Caught or out of chase time | The tiger shakes the player |
| Defeat: escaped alone | Reaching the gate with nobody calmed | Red sky, walking out |
| Defeat: time | The 5:00 clock runs out | The tiger shakes the player |

Every ending screen shows the proverb, the reason for the result and what made
the rumor grow, over a scene that keeps playing: the player's character walking
slowly out through the open gate, or the tiger on top of them, violent for the
first seconds and gentle once the text is up
(`rendering/infrastructure/ending_scene.py`).

## Audio

- Every witness line (claim, follow-up, reactions and the answer to silence) and
  every ending is spoken in Spanish, with a different voice per witness and
  subtitles on screen. One voice plays at a time; the ending waits for the last
  line to finish. `scripts/generate_voices.py` records the lines from the script.
- Everything else is synthesized: market ambience, a very quiet rain, footsteps,
  effects and a heartbeat that starts at 2 voices and speeds up during the chase.
- A light drizzle falls around the player and clears when the truth wins.
- A wooden sign over each witness names the place, using the same name as the guide.
- While a proof is open, the neighbours walk out of the line of sight to it.
- After 12 seconds on the same step, or at a scene whose turn has not come, faint
  gold chevrons on the floor lead the way. They fade out on arrival and never show
  during the angle puzzle.
- A diamond floats over the witness the player has to talk to: gold to listen to
  them, green once the player has the proof and must come back. At that moment the
  inner voice says who to return to and the floor trail appears without waiting.
- `E` acts on what the player looks at: a neighbour in the middle of the view is
  heard even right beside a proof or a witness.
- If the tiger catches the player, it screams over a red flash and the ambience
  fades out; the narrator waits for the scream to end.

## The Living Market

Townsfolk walk and gossip with lines that match the rumor level, stop when
approached and flee once the tiger is real. They keep their distance from each
other and walk around objects, characters and the spots where puzzles are solved. A giant claw shadow sways on the
plaza wall: it is what the magistrate takes for the beast, and it disappears once
the player explains it.
