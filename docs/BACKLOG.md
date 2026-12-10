# Improvement Backlog

Known weaknesses found by reviewing the game as a grader would (2026-12-10),
ordered by impact. Size: S (under an hour), M (a few hours), L (more).

## Player experience

| # | Weakness | Suggested fix | Size |
|---|----------|---------------|------|
| 1 | Recorded voices are from an earlier script and contradict the game (the first witness says the stripes were moving) | Re-record, or mute the lines that differ and keep subtitles | M |
| 2 | Pressing a number twice right after a mistake releases the tiger | Ignore answer keys for about 1.5 s after a mistake | S |
| 3 | A witness callout can overwrite the clue text just found, with no way to read it again | Show the clue inside the interrogation | S |
| 4 | Losing window focus does not pause the game | Pause on `WINDOWFOCUSLOST` | S |
| 5 | A mistake only tints the screen; the rules never say two mistakes are enough (the surprise is a design choice, see ADR-0002) | Say it in the rules card, not at the moment of the mistake | S |
| 6 | The interrogation does not say to press 1, 2 or 3, and the numeric keypad does nothing | Add the hint and map the keypad | S |
| 7 | "2 minutes without debunking anyone" is shown even after debunking some | Reword to "2 minutes without progress" | S |
| 8 | Fixed 1280x720 window: small text on a projector | Add full screen with scaling (`F11`) | M |
| 9 | The silk seller and the magistrate share one model; the boy looks like the friend | Tint them differently or add characters | M |
| 10 | From the third scene the chase can be won by running straight | Force one pounce before the gate | S |

## Graphics

| # | Weakness | Suggested fix | Size |
|---|----------|---------------|------|
| 11 | The moon in the sky is not where the shadow-casting light comes from | Use one direction for both | S |
| 12 | Particles render as single pixels because `PROGRAM_POINT_SIZE` is not enabled | Enable it | S |
| 13 | Normals use `mat3(u_model)`, wrong under non-uniform scale | Use the inverse transpose | S |
| 14 | No gamma/sRGB handling | Linearize textures and encode after tone mapping, then retune lights | M |
| 15 | The claw wall hides the pagoda, and the tiger reads as stacked blocks up close | Narrow the wall; replace the tiger model | M |

## Delivery

| # | Weakness | Suggested fix | Size |
|---|----------|---------------|------|
| 16 | Several assets have no confirmed license and the repository has no `LICENSE` | Check each source page or replace the asset | M |
| 17 | Confirm the grader has access to the private repository | Invite them or hand in an archive | S |
| 18 | Several assets exceed the 2 MB rule; two models are unused | Delete the unused ones, ship decimated versions | S |
| 19 | The API accepts unauthenticated writes with open CORS | Add a rate limit and restrict origins | S |

## Code health

| # | Weakness | Suggested fix | Size |
|---|----------|---------------|------|
| 20 | The legacy `opengl_renderer.py` is unused but still imported | Delete it with its smoke test and the `.obj` models | S |
| 21 | `moderngl_renderer.py` is very large | Split scene and HUD further | M |
| 22 | The web end-to-end test does not run in CI | Add it to the workflow (needs a token with `workflow` scope) | S |
