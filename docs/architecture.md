# Architecture Overview — Chenghu

Chenghu uses a **Modular Monolith** with **per-module Hexagonal Architecture (Ports & Adapters)** inside `apps/game`, paired with an optional FastAPI backend (`apps/api`) and web portal (`apps/web`) sharing `packages/contracts`.

## Tech Stack

| Component | Stack |
|-----------|-------|
| **Game (`apps/game`)** | Python 3.12+, `pygame-ce`, `ModernGL` (OpenGL 3.3 Core), `PyGLM`, `numpy` |
| **API (`apps/api`)** | `FastAPI`, `uvicorn`, `SQLite` |
| **Contracts (`packages/contracts`)** | `pydantic` v2 |
| **Web (`apps/web`)** | Static portal (HTML/CSS/JS) served by **Caddy** (auto-HTTPS) |
| **Tooling & QA** | `uv`, `pytest`, `ruff`, `import-linter`, Docker + Docker Compose |

## Module Structure

Modules under `apps/game/modules/<module>/` are vertical slices with this shape.
Each has only the layers it needs: `rendering` is all infrastructure, and
`audio` and `archive` have no application layer.

```text
modules/<module>/
├── domain/          # Entities, value objects, domain events, and ports (Protocols)
├── application/     # Use cases orchestrating domain via ports
├── infrastructure/  # Concrete adapters (PyGame/ModernGL, HTTP, local JSON)
├── tests/           # Co-located unit tests
└── public.py        # Only public entry point allowed for other modules
```

## Game Modules

| Module | Responsibility |
|--------|----------------|
| `rumor` | Match rules: rumor voices, timers, endings, and the interrogation script |
| `world` | Player movement and collisions, townsfolk, stamina and the tiger chase |
| `rendering` | ModernGL scene, shaders, post-processing and the HUD panels |
| `audio` | Recorded voice lines and synthesized ambience and effects |
| `archive` | Match results, over HTTP with a local JSON fallback |

`apps/game/session.py` is the application service that joins them: it turns
player input into domain calls and reacts to domain events (belief escalated,
sector debunked, tiger materialized, match ended).

## Frame Pipeline

1. Shadow map: the scene's depth seen from the moon, the same direction the sky
   draws it in.
2. Reflection: the world mirrored under the floor, into a half-resolution buffer.
3. Main pass: sky and scene into a 16-bit HDR framebuffer with 4x MSAA.
4. Bloom: bright areas blurred over a five-level chain.
5. Composite: bloom added and ACES tone mapping to the screen.
6. HUD: a 2D PyGame surface uploaded as a texture and drawn on top.

### Boundary Rules
- `domain/` must never import `pygame`, `moderngl`, `httpx`, `apps/api`, or another module's internals.
- Modules communicate only via `public.py` or domain events in `apps/game/shared/`.
- `apps/game/main.py` acts as the Composition Root, wiring concrete adapters to ports.

## Testing Pyramid

| Level | Location | Scope |
|-------|----------|-------|
| Unit | `apps/game/modules/<m>/tests/` | Domain rules, the chase balance and the interrogation script, with a fake clock and a seeded RNG |
| Integration / Contract | `apps/game/tests/integration/` | Archive adapter parity, session behaviour, audio and key handling |
| End-to-End | `apps/game/tests/e2e/` | Full simulated matches to every ending, using a fake clock and scripted input |
| Rendering | `apps/game/modules/rendering/tests/` | Framebuffer pixel readback and model validation |
| Architecture | `import-linter` in CI | Keeps modules independent and the `rumor` and `world` domains free of PyGame, OpenGL and other modules |

## Deployment (`deploy/`)

- **`apps/api`:** Containerized FastAPI service with persistent volume (Docker).
- **`apps/web`:** Static product portal served by Caddy with automatic HTTPS on the custom domain.
- **`apps/game`:** Desktop 3D client; connects to `apps/api` via `HttpApiArchiveAdapter` with automatic fallback to `LocalJsonArchiveAdapter`.
