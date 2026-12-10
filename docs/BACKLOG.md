# Improvement Backlog

Known weaknesses, ordered by how visible they are in a live demo.

## Player-visible

| # | Weakness | Suggested fix |
|---|----------|---------------|
| 1 | Dialogue portraits do not resemble the 3D witnesses | Render portraits from the actual models |
| 2 | Only two character meshes, so townsfolk repeat | Add two or three CC0 characters |
| 3 | Decimated faces look blocky up close | Use a finer grid for the three witnesses |
| 4 | The tiger leaps and rocks but its legs do not move | Extend the shader rig to four legs |
| 5 | A chase started next to the third witness can end in under a second | Spawn the tiger farther away or give a short head start |
| 6 | Walking north off-centre ends against the wall beside the exit gate | Widen the gate trigger |
| 7 | Speech bubbles can overlap the objective text | Clamp bubbles below the top bar |

## Delivery

| # | Weakness | Suggested fix |
|---|----------|---------------|
| 8 | Third-party models have no license or attribution file | Add `apps/game/assets/CREDITS.md` |
| 9 | Several models exceed the 2 MB asset rule | Ship pre-decimated versions |
| 10 | The API accepts unauthenticated writes with open CORS | Add a rate limit and restrict origins |

## Code health

| # | Weakness | Suggested fix |
|---|----------|---------------|
| 11 | The legacy `opengl_renderer.py` is unused | Delete it with its smoke test |
| 12 | `moderngl_renderer.py` is still very large | Split the HUD into its own module |
| 13 | Street bounds, character heights and garland rows are duplicated between modules and shaders | Define each once |
| 14 | Pause key routing in `main.py` has no tests | Extract input handling into a testable function |
