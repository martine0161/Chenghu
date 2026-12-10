# Architecture Overview — Chenghu

Chenghu uses a **Modular Monolith** with **per-module Hexagonal Architecture (Ports & Adapters)** inside `apps/game`, paired with an optional FastAPI backend (`apps/api`) and web portal (`apps/web`) sharing `packages/contracts`.

## Tech Stack

| Component | Stack |
|-----------|-------|
| **Game (`apps/game`)** | Python 3.12+, `pygame-ce`, `ModernGL` (OpenGL 3.3 Core), `PyGLM`, `numpy` |
| **API (`apps/api`)** | `FastAPI`, `uvicorn`, `SQLite` (scalable to PostgreSQL) |
| **Contracts (`packages/contracts`)** | `pydantic` v2 |
| **Web (`apps/web`)** | Static portal (HTML/CSS/JS) served by **Caddy** (auto-HTTPS) |
| **Tooling & QA** | `uv`, `pytest`, `ruff`, `import-linter`, Docker + Docker Compose |

## Module Structure

Every module under `apps/game/modules/<module>/` follows vertical slicing:

```text
modules/<module>/
├── domain/          # Entities, value objects, domain events, and ports (Protocols)
├── application/     # Use cases orchestrating domain via ports
├── infrastructure/  # Concrete adapters (PyGame/ModernGL, HTTP, local JSON)
├── tests/           # Co-located unit tests
└── public.py        # Only public entry point allowed for other modules
```

### Boundary Rules
- `domain/` must never import `pygame`, `moderngl`, `httpx`, `apps/api`, or another module's internals.
- Modules communicate only via `public.py` or domain events in `apps/game/shared/`.
- `apps/game/main.py` acts as the Composition Root, wiring concrete adapters to ports.

## Testing Pyramid

| Level | Location | Scope |
|-------|----------|-------|
| Unit | `apps/game/modules/<m>/tests/` | Domain rules and use cases with fake ports (`ClockPort`, `RngPort`) |
| Integration / Contract | `apps/game/tests/integration/` | Dual-adapter contract parity (`LocalJsonAdapter` vs `HttpApiAdapter`) + headless PyGame |
| End-to-End | `apps/game/tests/e2e/` | Full simulated 5-minute matches using `ClockPort` and scripted inputs |
| Architecture | CI (`import-linter` / pytest) | Enforces module boundaries and pure domain imports |

## Deployment (`deploy/`)

- **`apps/api`:** Containerized FastAPI service with persistent volume (Docker).
- **`apps/web`:** Static product portal served by Caddy with automatic HTTPS on the custom domain.
- **`apps/game`:** Desktop 3D client; connects to `apps/api` via `HttpApiAdapter` with automatic fallback to `LocalJsonAdapter`.
