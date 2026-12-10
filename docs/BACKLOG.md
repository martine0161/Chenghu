# Improvement Backlog

Known weaknesses found by reviewing the game as a grader would (2026-12-10),
ordered by impact. Size: S (under an hour), M (a few hours), L (more).

## Player experience

| # | Weakness | Suggested fix | Size |
|---|----------|---------------|------|
| 1 | Several lines have no recorded voice | Record them again from the current script | M |
| 2 | Fixed 1280x720 window: small text on a projector | Add full screen with scaling (`F11`) | M |
| 3 | The silk seller and the magistrate share one model; the boy looks like the friend | Tint them differently or add characters | M |

## Graphics

| # | Weakness | Suggested fix | Size |
|---|----------|---------------|------|
| 4 | Normals use `mat3(u_model)`, wrong under non-uniform scale | Use the inverse transpose | S |
| 5 | No gamma/sRGB handling | Linearize textures and encode after tone mapping, then retune lights | M |
| 6 | The claw wall hides the pagoda, and the tiger reads as stacked blocks up close | Narrow the wall; replace the tiger model | M |

## Delivery

| # | Weakness | Suggested fix | Size |
|---|----------|---------------|------|
| 7 | Several assets have no confirmed license and the repository has no `LICENSE` | Check each source page or replace the asset | M |
| 8 | Confirm the grader has access to the private repository | Invite them or hand in an archive | S |
| 9 | Several assets exceed the 2 MB rule; two models are unused | Delete the unused ones, ship decimated versions | S |
| 10 | The API accepts unauthenticated writes with open CORS | Add a rate limit and restrict origins | S |

## Code health

| # | Weakness | Suggested fix | Size |
|---|----------|---------------|------|
| 11 | The legacy `opengl_renderer.py` is unused but still imported | Delete it with its smoke test and the `.obj` models | S |
| 12 | `moderngl_renderer.py` is very large | Split scene and HUD further | M |
| 13 | The web end-to-end test does not run in CI | Add it to the workflow (needs a token with `workflow` scope) | S |
