# Copilot Continuation Guide

## Resume point

Continue with Phase 1 after Phase 0 baseline verification and lint cleanup. Preserve
the existing Antigravity files, especially the current SQLAlchemy, dataset, model,
frontend, and AURA schema work.

## Verified state

- 32 pytest tests pass
- Ruff passes for `src` and `tests`
- React TypeScript/Vite production build passes
- The FastAPI app exposes `/api/v1/health`, overview, bank network, training,
  scoring, governance and experiments routes
- Docker Compose configuration exists but has not been verified with Docker Desktop

## Before changing code

1. Read `docs/IMPLEMENTATION_STATUS.md`.
2. Run `.\.venv\Scripts\python.exe --version`.
3. Run `.\.venv\Scripts\pytest.exe -q`.
4. Run `.\.venv\Scripts\ruff.exe check src tests`.
5. Inspect the affected package and tests before editing.

## Phase order

Phase 0 -> 1 -> 2 -> 3 -> 4 -> 5 -> 6 -> 7 -> 8 -> 9 -> 10 -> 11 -> 12 -> 13 -> 14.

Dependency-driven corrections may be made, but any intentional deviation from D1-D13
must be documented here and in the implementation status file.

## Progress rules

- Do not fabricate measurements or test results.
- Keep raw transaction rows in local data boundaries.
- Keep P1 DP and P2 masked SecAgg as separate, explicitly labeled profiles.
- Update this file and `docs/IMPLEMENTATION_STATUS.md` after each verified phase gate.
