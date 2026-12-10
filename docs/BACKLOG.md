# Improvement Backlog

Known weaknesses, ordered by how visible they are in a live demo.

## Player-visible

| # | Weakness | Suggested fix |
|---|----------|---------------|
| 1 | Dialogue portraits do not resemble the 3D witnesses | Render portraits from the actual models |
| 2 | Only two character meshes, so townsfolk repeat | Add two or three CC0 characters |

## Delivery

| # | Weakness | Suggested fix |
|---|----------|---------------|
| 3 | Several assets have no confirmed license (see `apps/game/assets/CREDITS.md`) | Check each download page, or replace the asset |
| 4 | Several models exceed the 2 MB asset rule, and two are not used at all | Delete the unused ones and ship pre-decimated versions |
| 5 | The API accepts unauthenticated writes with open CORS | Add a rate limit and restrict origins |

## Code health

| # | Weakness | Suggested fix |
|---|----------|---------------|
| 6 | The legacy `opengl_renderer.py` is unused | Delete it with its smoke test |
| 7 | `moderngl_renderer.py` is still very large | Split the HUD into its own module |
| 8 | Street bounds, character heights and garland rows are duplicated between modules and shaders | Define each once |
| 9 | The web end-to-end test does not run in CI | Add it to the workflow (needs a token with `workflow` scope) |
