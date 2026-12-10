# ADR-0001: Project Naming (`chenghu`) and Core Architecture

- **Status:** Accepted
- **Date:** 2026-11-27

## Context

We are building a PyGame videogame for a university computer graphics project (2-person team, deadline December 11). The game must center on the proverb **"Three people make a tiger"**, run in at most 5 minutes, be immediately understandable by a first-time player, and support long-term product growth beyond the presentation (custom domain, optional backend API).

## Decisions

### 1. Project Name: `chenghu`
- **Origin:** Derived from the Chinese idiom *Sān rén chéng hǔ* (三人成虎 — "three men make a tiger"), recorded in the *Strategies of the Warring States* (*Zhànguó Cè*). In the story, Pang Cong warns the King of Wei that even though no tiger roams the market, if three independent people claim they saw one, the king will believe it.
- **Why `chenghu`:**
  - Single-word, memorable identifier suitable for a GitHub repository, Python package, and custom web domain.
  - Directly encodes the core game theme (social contagion, rumor amplification, and perception vs. truth) without spoiling the mechanics.

### 2. Architecture: Modular Monolith + Hexagonal (Per Module)
- Each functional module under `apps/game/modules/<name>/` owns its `domain/`, `application/`, `infrastructure/`, `tests/`, and a single `public.py` boundary.
- Cross-module communication uses `public.py` facades or domain events (`shared/`), enforced by import boundary checks.
- Pure domain logic never imports `pygame`, `time`, or `random` directly; time is injected through `ClockPort` and randomness through a seeded `random.Random`, so tests are deterministic.

### 3. Backend Integration: Offline-First Dual Adapter
- `apps/api` (FastAPI) and `apps/web` live in the monorepo and deploy via Docker + Caddy on a VPS.
- Because live university demos cannot fail on campus Wi-Fi or server downtime, any persistence/leaderboard port provides both `HttpApiArchiveAdapter` and a zero-dependency `LocalJsonArchiveAdapter` fallback.

## Consequences

- **Positive:** Domain rules and full 5-minute match simulations run headlessly in milliseconds; code is cleanly split for 2 parallel developers.
- **Tradeoff:** Slightly more initial scaffolding than a single-script PyGame prototype, mitigated by keeping module count small and focused.
