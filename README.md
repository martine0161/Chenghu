# Chenghu

A 3D first-person PyGame + ModernGL (OpenGL 3.3 Core) psychological quest inspired by the proverb **"Three people make a tiger"** (*Sān rén chéng hǔ*, 三人成虎): how lies, prejudice, and collective panic turn fiction into reality.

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

# 4. Web portal end-to-end (first time: npm install; npx playwright install chromium)
npm run test:web
```

## Controls

| Key | Action |
|-----|--------|
| `W A S D` / `Shift` / mouse | Move, run, look |
| `E` | Examine clues, confront witnesses, listen to townsfolk |
| `F` or right click | Fear Vision |
| `1` / `2` | Answer a witness |
| `Esc` | Pause (`Q` quits from the pause menu) |
| `R` | Play again (from the pause or ending screen) |

## Graphics Techniques

| Technique | Where (`apps/game/modules/rendering/infrastructure/`) |
|-----------|-------|
| Shadow mapping with 3x3 PCF, contact shadows | `shaders.py` |
| Skeleton-free vertex-shader character animation (idle, walk, gesture) | `shaders.py` |
| Procedural sky: stars, moon, mountain silhouettes | `sky.py` |
| Procedural architecture baked into one draw call per material | `scenery.py`, `clue_props.py` |
| Vertex-clustering mesh decimation | `glb_loader.py` |
| Blinn-Phong point lights, fog, Fresnel auras, bloom, ACES tone mapping | `shaders.py`, `moderngl_renderer.py` |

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
