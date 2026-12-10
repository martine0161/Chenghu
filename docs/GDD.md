# Game Design Document (GDD) — Chenghu

- **Status:** Accepted (Story Mode — "Three People Make a Tiger")
- **Genre:** 3D First-Person Narrative Tension / Investigation
- **Platform:** Desktop (`pygame-ce` + `ModernGL` + `pygame.mixer` audio) with Web Portal (`apps/web`)
- **Target Playtime:** 3:30 to 4:30 minutes (300 seconds hard cap)

## High Concept & Symbolic Meaning

**Chenghu** translates the proverb *"Three people make a tiger"* (*Sān rén chéng hǔ*) into a short-form 3D story about **lies, prejudice, and collective panic**. At the start, **no tiger exists**—only an unfounded rumor (`1/3` voices). As people repeat false accusations, their collective fear literally materializes into a 3D Tiger.

## Opening Hook (0:00 – 0:45)

1. **The Awakening:** The camera starts low, blurred, and swaying outside the night market. A friend wakes you up (*"What are you doing lying here?"*) as you recall a nightmare of fleeing a tiger.
2. **Fear Vision (`Right Click` / `F`):** Looking at your friend awakens your ability to see people's fear as a pulsing colored aura.
3. **Explicit Rule:** A rumor has already started (`1/3` voices). You have 5 minutes to walk the market's 3 sequential scenes and stop the lie before 3 voices make the tiger real.

## Audio & Pacing

- **Voiceovers + 1-Line Subtitles:** Spoken Spanish dialogue (`.mp3` via `pygame.mixer`) paired with concise subtitles keeps pacing natural (~4 minutes) without walls of text.
- **Reactive Soundscape:** A procedural loop of market murmur, crickets and plucked strings; from `2/3` a heartbeat joins and speeds up at `3/3` while the market hushes.
- **Living Market:** Townsfolk walk and gossip, stop when approached, say lines that match the rumor level (`E`) and flee once the tiger is real.

## Core Rule & All Endings (Corner-to-Corner)

In each of the 3 scenes, use **Fear Vision** to spot the real evidence (vs. a misleading decoy) before confronting the witness. Each scene has its own pair of objects (silk on a nail / foreigner's bag, clawed paw prints / cracked jar, pine branch before a flame / fallen spear), and the truthful answer appears in a random slot:
- **Present real evidence** -> Witness calms down (+1 Scene Resolved; rumor stays flat).
- **Wrong evidence / give in to fear** -> Witness panics (**+1 Tiger Voice**).
- **Stalling** -> Every 120 seconds without progress the rumor gains a voice on its own.

| Ending | Exact Condition | 3D & Audio | Final Message |
|--------|-----------------|------------|---------------|
| **Full Victory** | All 3 scenes resolved with `1/3` voices before 5:00 | Dawn light over the market | *"Lies die when someone dares to look at the facts."* |
| **Bitter Victory** | All 3 scenes handled with `2/3` voices, or escaping through the gate during the chase | Dawn light, shadow tiger | *"You stopped the beast in time, yet a lie still took root."* |
| **Defeat: Tiger Born** | Rumor reaches `3/3` and the tiger catches you | Red sky, crowd flees, the tiger charges | *"No one saw a tiger... until three voices pointed at it."* |
| **Defeat: Timeout** | Timer hits `00:00` | Ending screen and voice-over | *"Silence also feeds the lie. You arrived too late."* |
