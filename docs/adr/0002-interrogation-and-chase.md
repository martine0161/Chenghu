# ADR-0002: Two-Question Interrogation and a Chase That Can Be Lost

- **Status:** Accepted
- **Date:** 2026-12-10

## Context

Playthrough reviews of the first version found that the game did not meet its own
goal of being understood by a first-time player:

- Each witness was one question with two answers, and the prompt hinted at the
  right one.
- Walking was faster than the tiger, so the chase could not be lost.
- Escaping counted as a victory even with nothing debunked.
- No screen stated how to win or lose.

## Decisions

### 1. Two questions per witness, three answers each
Doubt the story first, then prove what it was. This teaches the lesson of the
proverb (check the source, then check the evidence).

*Rejected:* three questions. The first one ("how do you approach them?") gave
itself away, since the polite option is always right, and nine reads made the
game slow.

### 2. The tiger is a surprise
A mistake shows no warning; the red screen and the heartbeat carry the tension.
The rules screen explains that the rumor grows with mistakes, and the ending
explains which ones released the tiger.

### 3. The tiger only catches by pouncing
It stays on the player's heels and announces each leap, so the outcome depends on
reacting, not on raw speed. Stamina stops the player from sprinting through, and
the gate takes 8 s to open so the chase cannot be skipped.

*Rejected:* simply raising the tiger's speed, which makes the chase either
impossible or trivial.

### 4. Escaping is only a victory if a lie was taken apart
Surviving without debunking anyone ends in defeat, with its own explanation.

### 5. The chase is inside the 5 minutes
Its time limit is capped by the match clock, so a match never exceeds 5:00.

## Consequences

- **Positive:** the rules are written on screen, every defeat has a stated cause,
  and difficulty is tunable through a few constants covered by simulation tests.
- **Update after playtesting:** one mistake was too harsh, so the first one is
  now only a warning, the stall timer went from 120 s to 180 s, and the pounce
  warning from 0.75 s to 1 s.
- **Tradeoff:** recorded lines that no longer matched the new script were
  removed, so part of the dialogue is subtitles only.
