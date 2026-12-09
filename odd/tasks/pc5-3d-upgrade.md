# PC5 3D Upgrade & GitHub Baseline — Chenghu

Feature tracking for pushing the baseline to GitHub and upgrading Chenghu's 3D rendering, assets, gameplay polish, and 3D test suite using adapted patterns from PC4.

## Specs

- `S1`: Initialize Git in `chenghu/`, add `.gitignore`, and push the current baseline to `https://github.com/martine0161/Chenghu.git`.
- `S2`: Adapt textures (Poly Haven diffuse maps + procedural 2D `pygame.Surface` textures) and 3D `.obj` models (converted from PC4 GLTF props: `street_lamp_02`, `ceramic_vase_02`, `painted_wooden_bench`) into `apps/game/assets/` and `obj_loader.py` with bounding-box normalization (`normalize_mesh`).
- `S3`: Upgrade `OpenGLStoryRenderer` (`opengl_renderer.py`) to render 3D textured ground/stalls/walls, normalized `.obj` props (with box fallback), `F3` 3D spatial debug overlay (`WallBox` wireframes, `interact_radius`, player/tiger coords), and make Fear Vision (`[F]`) genuinely required to distinguish real evidence from decoys.
- `S4`: Adapt the 3D test suite from PC4: (1) full-route spatial/collision navigability test in `test_world.py`, (2) real `.obj` mesh & normalization tests in `test_obj_loader.py`, (3) `CLIMAX_CHASE` escape (`VICTORY_BITTER` via gate) and `DEFEAT_TIMEOUT` E2E coverage in `test_match_e2e.py`, and (4) `OpenGLStoryRenderer` headless/smoke test.
- `S5`: Verify with `ruff`, `import-linter`, and `pytest`, then commit and push the upgraded work to `https://github.com/martine0161/Chenghu.git`.

## Tasks

- [ ] `T1` (`S1`) — Initialize git, `.gitignore`, baseline commit, and push to `origin main` | route: inline | commit: pending
- [ ] `T2` (`S2`) — Copy adapted Poly Haven textures and convert PC4 GLTF props to normalized `.obj` assets | route: inline | commit: pending
- [ ] `T3` (`S3`) — Upgrade `OpenGLStoryRenderer`, `main.py`, and Fear Vision clue distinction + `F3` debug overlay | route: inline | commit: pending
- [ ] `T4` (`S4`) — Add adapted 3D spatial, `.obj`, E2E climax/timeout, and renderer smoke tests | route: inline | commit: pending
- [ ] `T5` (`S5`) — Run full verification (`ruff`, `import-linter`, `pytest`) and push to GitHub | route: inline | commit: pending

## Log

- `L1`: User request: "si pero adaptado a lo que nosotros buscamos en la pc5 por favor. arranca pero primero. sube el trabajo a mi repo de github https://github.com/martine0161/Chenghu.git /goal/goal"
