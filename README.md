# Chenghu

A 3D first-person PyGame + ModernGL (OpenGL 3.3 Core) psychological quest inspired by the proverb **"Three people make a tiger"** (*Sān rén chéng hǔ*, 三人成虎): how lies, prejudice, and collective panic turn fiction into reality.

![Night market](docs/screenshots/night-market.jpg)

| Fear Vision | Interrogation | The tiger |
|---|---|---|
| ![Fear Vision](docs/screenshots/fear-vision.jpg) | ![Interrogation](docs/screenshots/interrogation.jpg) | ![Tiger](docs/screenshots/tiger.jpg) |

## Requirements

- [uv](https://docs.astral.sh/uv/getting-started/installation/) (it installs Python 3.12+ if needed)
- A GPU with OpenGL 3.3
- Node.js, only for the web portal end-to-end test

## Quick Path

```powershell
# 1. Install dependencies
uv sync

# 2. Run the 3D Story Mode game
.\.venv\Scripts\python.exe apps\game\main.py

# 3. Run all tests, linter, and architecture boundary checks
.\.venv\Scripts\pytest.exe -q
.\.venv\Scripts\ruff.exe check apps/game apps/api packages/contracts
$env:PYTHONPATH="apps/game"; .\.venv\Scripts\lint-imports.exe

# 4. Web portal end-to-end (the first two lines are needed only once)
npm install
npx playwright install chromium
npm run test:web
```

## Controls

| Key | Action |
|-----|--------|
| `W A S D` / `Shift` / mouse | Move, run, look |
| `E` | Examine clues, confront witnesses, listen to townsfolk |
| `F` or right click | Fear Vision |
| `1` / `2` / `3` | Answer a witness (15 s per question) |
| `A` / `D` | Dodge the tiger's pounce during the chase |
| `Esc` | Pause (`Q` quits from the pause menu) |
| `R` | Play again (from the pause or ending screen) |
| `F1` | Show the graphics technique panel |
| `F2`, `F4`–`F9` | Switch one graphics technique on or off |

## Graphics Techniques

| Technique | Where (`apps/game/modules/rendering/infrastructure/`) |
|-----------|-------|
| Shadow mapping with 3x3 PCF, contact shadows | `shaders.py` |
| Skeleton-free vertex-shader character animation (idle, walk, gesture) | `shaders.py` |
| Procedural sky: stars, moon, mountain silhouettes | `sky.py` |
| Procedural architecture baked into one draw call per material | `scenery.py`, `clue_props.py` |
| Vertex-clustering mesh decimation | `glb_loader.py` |
| Planar reflection on the wet ground, weighted by Fresnel (`F6`) | `shaders.py`, `moderngl_renderer.py` |
| Multi-pass bloom over a five-level mip chain (`F4`) | `bloom.py` |
| 4x multisample anti-aliasing in an HDR framebuffer (`F5`) | `moderngl_renderer.py` |
| Blinn-Phong point lights, fog, Fresnel auras, ACES tone mapping | `shaders.py`, `moderngl_renderer.py` |

![Live technique panel](docs/screenshots/techniques.jpg)

For presenting the project see the [demo script](docs/DEMO.md). Asset licenses
are listed in [CREDITS](apps/game/assets/CREDITS.md).

## Optional Backend & Web Portal

```powershell
# Run FastAPI backend locally
.\.venv\Scripts\uvicorn.exe apps.api.main:app --reload

# Connect the 3D game to the live API (falls back to local JSON if offline)
$env:CHENGHU_API_URL="http://localhost:8000"
.\.venv\Scripts\python.exe apps\game\main.py

# Production deploy (API + Caddy web portal with auto-HTTPS)
cd deploy
docker compose up -d --build
```

## Repository Layout

| Path | Purpose |
|------|---------|
| `apps/game/` | PyGame-ce + ModernGL 3D client (Modular Monolith + per-module Hexagonal) |
| `apps/api/` | FastAPI + SQLite backend for collective rumor statistics |
| `apps/web/` | Web portal for custom domain (`index.html`, `styles.css`, `app.js`) |
| `packages/contracts/` | Shared Pydantic v2 DTOs between `game` and `api` |
| `docs/` | [GDD](docs/GDD.md), [Architecture](docs/architecture.md), and [ADR-0001](docs/adr/0001-naming-and-architecture.md) |
| `deploy/` | `Dockerfile.api`, `Caddyfile`, and `docker-compose.yml` |
