## Summary

<!-- Briefly describe what changed and why. -->

## Type of Change

- [ ] `feat` — New feature or 3D/gameplay addition
- [ ] `fix` — Bug fix
- [ ] `refactor` — Code restructuring without behavior change
- [ ] `test` — New or updated tests
- [ ] `docs` / `chore` — Documentation, CI, or repository maintenance

## Checklist

- [ ] Branch created from up-to-date `main` (no direct push to `main`)
- [ ] `ruff check apps/game apps/api packages/contracts` passes
- [ ] `pytest -q` passes
- [ ] `PYTHONPATH=apps/game lint-imports` keeps all architecture contracts
- [ ] No forbidden/untracked artifacts (`.venv/`, `data/*.db`, `odd/`, redundant `.gitkeep`)
- [ ] Reviewed by teammate (Martin Centeno / Piero Castillo)
