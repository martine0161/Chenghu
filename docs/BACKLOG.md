# Improvement Backlog

Known weaknesses found by reviewing the game as a grader would (2026-12-10),
ordered by impact. Size: S (under an hour), M (a few hours), L (more).

## Player experience

| # | Weakness | Suggested fix | Size |
|---|----------|---------------|------|
| 1 | Several lines have no recorded voice | Record them again from the current script | M |
| 2 | Fixed 1280x720 window: small text on a projector | Add full screen with scaling (`F11`) | M |

## Graphics

| # | Weakness | Suggested fix | Size |
|---|----------|---------------|------|
| 3 | No gamma/sRGB handling | Linearize textures and encode after tone mapping, then retune lights | M |
| 4 | The claw wall hides the pagoda; the tiger reads as stacked blocks up close and its shadow stage is hard to read as a tiger | Narrow the wall; replace the tiger model | M |

## Delivery

| # | Weakness | Suggested fix | Size |
|---|----------|---------------|------|
| 5 | Several assets have no confirmed license and the repository has no `LICENSE` | Check each source page or replace the asset | M |
| 6 | Confirm the grader has access to the private repository | Invite them or hand in an archive | S |
| 7 | Several assets exceed the 2 MB rule; two models are unused | Delete the unused ones, ship decimated versions | S |
| 8 | The API accepts unauthenticated writes with open CORS | Add a rate limit and restrict origins | S |

## Code health

| # | Weakness | Suggested fix | Size |
|---|----------|---------------|------|
| 9 | The legacy `opengl_renderer.py` is unused but still imported | Delete it with its smoke test and the `.obj` models | S |
| 10 | `moderngl_renderer.py` is very large | Split scene and HUD further | M |
| 11 | The web end-to-end test does not run in CI | Add it to the workflow (needs a token with `workflow` scope) | S |
