# MILESTONE 04 — Persistent Task State

**Date:** 2026-08-12
**Status:** ✅ COMPLETE

## Acceptance criteria (M4 / PHASE 1)
- [x] **A goal survives a process restart** (PostgreSQL is canonical truth)
- [x] Full FastAPI surface: /goals, /tasks, /runs, /approvals, /scheduler/jobs, /health, /metrics
- [x] §41 happy path (create → plan → tasks → run → persisted state) works

## What was built
- `app/api/` — FastAPI app + route modules (goals, tasks, runs, approvals, scheduler, health/metrics).
- `tests/e2e/test_restart_resume.py` — **PASS**:
  - goal + planned tasks survive engine restart (fresh connection pool)
  - orchestration resumes on a fresh graph instance and completes the goal
- `tests/integration/test_api.py` — **PASS** (goal CRUD, tasks, metrics, schedule CRUD, approval flow).

## Restart verification (real evidence)
- `uv run pytest tests/e2e/test_restart_resume.py` → **PASS**
- Live E2E: goal created → run through real gateway → status `completed`, all tasks
  `completed`, judge `Decision` persisted.

## Notes
- State lives in PostgreSQL (`goals`, `tasks`, `task_dependencies`, `agent_runs`,
  `reviews`, `decisions`, `audit_log`, …) via Alembic migrations. The LangGraph
  checkpointer is in-memory; DB is the durable checkpoint (documented in DECISIONS).
