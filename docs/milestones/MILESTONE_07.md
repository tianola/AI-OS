# MILESTONE 07 — Orchestrator Worker & Scheduler Loop

**Date:** 2026-08-12
**Status:** ✅ COMPLETE

## Acceptance criteria (M7 / PHASE 2)
- [x] Long-running worker picks up `created` goals and runs them through the graph
- [x] Crash handling: failed goal marked `failed` with error, worker keeps running
- [x] In-flight tracking prevents double-execution of the same goal
- [x] Cron scheduler loop (when `scheduler_enabled=true`) creates goals from schedules
- [x] CLI entry: `python -m app.workers.run [--once] [--poll N]`
- [x] Dockerized: `docker compose up` runs `api` + `worker` + `postgres` + `redis`

## What was built
- `app/workers/orchestrator.py` — `OrchestratorWorker`: poll loop, `next_goal_id`
  (oldest `created` not in flight), `tick` (mark running → `run_goal` → cleanup).
- `app/workers/run.py` — CLI entry (single tick with `--once` or daemon loop;
  starts the scheduler when enabled).
- `app/scheduler/service.py` — added `start()` (daemon thread); existing cron matcher.
- `Dockerfile` — uv-based runtime image (API default CMD).
- `docker-compose.yml` — added `api` (:8000) and `worker` services on top of
  postgres/redis with health checks.

## Evidence
- `uv run pytest tests/unit/test_worker.py` → **PASS**
  - next_goal ordering + status filter
  - tick completes a goal (mocked `run_goal`)
  - tick marks failed on crash
  - cron matcher (minute/hour/day/month/weekday, `*`, invalid input)
- `uv run pytest tests/integration/test_security.py` → **PASS** (permission grant API + gating)

## Notes
- Worker uses Postgres as the durable queue (no Redis dependency for correctness).
- `workspaces/` sandbox roots are created per project/goal and gitignored.
