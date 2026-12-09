# Chenghu

A 3D first-person PyGame + PyOpenGL psychological quest inspired by the proverb **"Three people make a tiger"** (*Sān rén chéng hǔ*, 三人成虎): how lies, prejudice, and collective panic turn fiction into reality.

## Quick Path

```powershell
# 1. Install dependencies
uv sync

# 2. Run the 3D Story Mode game
.\.venv\Scripts\python.exe apps\game\main.py

# 3. Run all tests, linter, and architecture boundary checks
.\.venv\Scripts\pytest.exe -q
.\.venv\Scripts\ruff.exe check apps/game apps/api packages/contracts
.\.venv\Scripts\lint-imports.exe
```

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
| `apps/game/` | PyGame-ce + PyOpenGL 3D client (Modular Monolith + per-module Hexagonal) |
| `apps/api/` | FastAPI + SQLite backend for collective rumor statistics |
| `apps/web/` | Web portal for custom domain (`index.html`, `styles.css`, `app.js`) |
| `packages/contracts/` | Shared Pydantic v2 DTOs between `game` and `api` |
| `docs/` | [GDD](docs/GDD.md), [Architecture](docs/architecture.md), and [ADR-0001](docs/adr/0001-naming-and-architecture.md) |
| `deploy/` | `Dockerfile.api`, `Caddyfile`, and `docker-compose.yml` |
