# Chenghu

A 3D first-person PyGame + ModernGL (OpenGL 3.3 Core) psychological quest inspired by the proverb **"Three people make a tiger"** (*Sān rén chéng hǔ*, 三人成虎): how lies, prejudice, and collective panic turn fiction into reality.

![Night market](docs/screenshots/night-market.jpg)

| Fear Vision | Interrogation | The tiger |
|---|---|---|
| ![Fear Vision](docs/screenshots/fear-vision.jpg) | ![Interrogation](docs/screenshots/interrogation.jpg) | ![Tiger](docs/screenshots/tiger.jpg) |
| **Rules on the title screen** | **The claws on the wall** | **Ending that explains why** |
| ![Title](docs/screenshots/title.jpg) | ![Claw shadow](docs/screenshots/claw-shadow.jpg) | ![Ending](docs/screenshots/ending.jpg) |

## How to Play

A rumor says there is a tiger in the night market. Nobody has seen it. If one
person says it, you do not believe it; if three do, you do — and here it also
becomes real.

1. At each of the 3 scenes, in order, hear the witness, then find their proof further on
   (`F` makes it glow) and examine it (`E`).
2. Find the angle: move until the floating shards fit around the object. The cloth
   becomes the tiger's chest, the prints its paws, the shadow its claw; then you
   see what was really there.
3. Go back and question the witness: first doubt the story, then show what it really was.
4. **You win** by debunking all three. **You lose** if the 5 minutes run out or
   the tiger catches you. Your first mistake is only a warning and each witness can convince only one more person; with three, it is real: sprint to the gate and
   dodge its pounces. Escaping only counts if you debunked at least one witness.

Full rules in the [GDD](docs/GDD.md).

## Requirements

- [uv](https://docs.astral.sh/uv/getting-started/installation/) (it installs Python 3.12+ if needed)
- A GPU with OpenGL 3.3
- Node.js, only for the web portal end-to-end test

## Quick Path

Windows (PowerShell). On Linux or macOS use `uv run` instead of the
`.venv\Scripts` paths, for example `uv run python apps/game/main.py`.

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
| `1` / `2` / `3` | Answer a witness (30 s per question) |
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
| Three Blinn-Phong point lights, diffuse garland glow, squared exponential fog, Fresnel auras, ACES tone mapping | `shaders.py`, `moderngl_renderer.py` |

![Live technique panel](docs/screenshots/techniques.jpg)

Asset licenses are listed in [CREDITS](apps/game/assets/CREDITS.md).

## Downloadable Game & Online Board

The title screen asks for the player's name. The downloaded game uploads each
result to `https://chenghu.m6dreamer.com`; running from source uploads nothing
unless `CHENGHU_API_URL` is set.

```powershell
# Build dist/Chenghu-Windows.zip
uv run --with pyinstaller python scripts/build_windows.py

# Online board (Cloudflare Workers + D1), from deploy/cloudflare
node --test worker.test.mjs
npx wrangler@4 login
npx wrangler@4 deploy
npx wrangler@4 d1 execute chenghu --remote --file=schema.sql
```

## Optional Backend & Web Portal

```powershell
# Run FastAPI backend locally
.\.venv\Scripts\uvicorn.exe apps.api.main:app --reload

# Connect the 3D game to the live API (falls back to local JSON if offline)
$env:CHENGHU_API_URL="http://localhost:8000"
.\.venv\Scripts\python.exe apps\game\main.py

# Production deploy (API + Caddy web portal).
# Set CHENGHU_DOMAIN to your domain for public HTTPS; it defaults to localhost.
cd deploy
docker compose up -d --build
```

## Repository Layout

| Path | Purpose |
|------|---------|
| `apps/game/` | PyGame-ce + ModernGL 3D client (Modular Monolith + per-module Hexagonal) |
| `apps/api/` | FastAPI + SQLite backend for collective rumor statistics |
| `apps/web/` | Web portal for custom domain (`index.html`, `styles.css`); results are private, in `/admin` |
| `packages/contracts/` | Shared Pydantic v2 DTOs between `game` and `api` |
| `docs/` | [GDD](docs/GDD.md), [Architecture](docs/architecture.md), [ADR-0001](docs/adr/0001-naming-and-architecture.md), [ADR-0002](docs/adr/0002-interrogation-and-chase.md) |
| `deploy/` | `Dockerfile.api`, `Caddyfile`, and `docker-compose.yml` |
