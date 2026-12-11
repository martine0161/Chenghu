# AGENTS.md — Chenghu Project Rules & Collaboration Guide

Authoritative engineering, Git workflow, and architecture rules for human contributors and AI coding agents working on **Chenghu** (PC5 — Computer Graphics).

## 1. Team & Ownership

- **Contributors:** Martin Centeno & Piero Castillo
- **Collaboration model:** Parallel development split by vertical modules (`apps/game/modules/<name>/`, `apps/api/`, `apps/web/`, `packages/contracts/`).

## 2. Git & Pull Request Workflow (MANDATORY)

1. **No direct pushes to `main`:** Every change MUST be developed on a dedicated branch created from an up-to-date `main` and integrated exclusively through a Pull Request targeting `main`.
2. **Branch naming:** `<type>/<short-kebab-description>`
   - Examples: `feat/audio-voiceovers`, `fix/climax-chase-balance`, `refactor/obj-loader`, `test/spatial-navigability`, `chore/repo-hygiene`.
3. **Pull Request policy:**
   - Fill out `.github/pull_request_template.md`.
   - Keep PRs focused and reviewable (aim for <= 400 authored lines of code per PR, excluding binary assets).
   - All CI checks (`ruff`, `pytest`, `import-linter`) MUST be green before merge.
   - Peer review from the other teammate (**Martin Centeno <-> Piero Castillo**) is required before merging into `main`.
4. **Commit convention:** Use **Conventional Commits** (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`). Never add `Co-Authored-By` or AI attribution trailers.

## 3. Architecture & Module Boundaries

Chenghu follows a **Modular Monolith + per-module Hexagonal Architecture (Ports & Adapters)** inside `apps/game`:

- `domain/` must stay pure: never import `pygame`, `OpenGL`, `httpx`, `apps/api`, or another module's internals.
- Cross-module communication goes strictly through `modules/<name>/public.py` or domain events in `apps/game/shared/`.
- `apps/game/main.py` is the Composition Root wiring concrete adapters to ports.
- Persistence must stay **offline-first**: any backend integration (`HttpApiArchiveAdapter`) must preserve its zero-network fallback (`LocalJsonArchiveAdapter`).

## 4. Repository Hygiene (What MUST NOT Be Committed)

- **Never commit:** `.venv/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `.import_linter_cache/`, local SQLite/JSON runtime files (`data/*.db`, `data/*.json`), `.env` files, logs (`*.log`), or local AI/agent tracking folders (`odd/`).
- **No redundant `.gitkeep` files:** Keep `.gitkeep` only inside genuinely empty directories (e.g. `apps/game/assets/fonts/`). Remove `.gitkeep` as soon as real files are added to a folder.
- **Assets discipline:** Keep binary textures/models/audio lightweight (< 2 MB per file) and CC0 or properly licensed.

## 5. Mandatory Verification Before Opening a PR

Run all verification layers locally (and ensure CI passes) — **smoke tests that ignore visual output are NOT sufficient**:

```powershell
# 1. Lint
uv run ruff check apps/game apps/api packages/contracts

# 2. Tests (unit, integration, contract, E2E, 3D pixel-readback & GLB validation)
uv run pytest -q

# 3. Architecture boundary contracts
$env:PYTHONPATH="apps/game"
uv run lint-imports

# 4. Web Portal + API End-to-End (Playwright)
node apps/web/tests/e2e_portal.mjs
```

### Mandatory End-to-End Visual & Functional Gates

- **3D Rendering Gate (PyGame + ModernGL):** Every PR touching `modules/rendering/` MUST pass automated **framebuffer pixel-readback assertions** (`test_moderngl_renderer.py` verifying non-black frames, distinct states across Title / Street / Fear Vision / Interrogation / Climax, and valid normalized `.glb` assets) AND visual screenshot inspection before claiming completion.
- **Spatial & Controls Gate:** Every PR touching `modules/world/` or input MUST verify directional movement (including right-hand strafe `D`/`A`), collision-free story waypoints, and E2E match endings.
- **Web + API Gate (Playwright):** Every PR touching `apps/web/` or `apps/api/` MUST pass the Playwright E2E check (`apps/web/tests/e2e_portal.mjs`) verifying zero console errors, zero failed HTTP requests, both download buttons and the admin button. The public page must not show results; they are only in `/admin`.

## 6. Language Conventions

- **English:** Source code, identifiers, comments, commits, PR titles/descriptions, and technical documentation (`docs/architecture.md`, `AGENTS.md`, ADRs).
- **Spanish:** Player-facing in-game dialogue, HUD copy, endings, and the static web portal (`apps/web/`).
