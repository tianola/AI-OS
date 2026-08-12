# MILESTONE 09 — Scheduler & Worker hardening

**Date:** 2026-08-12
**Status:** ✅ COMPLETE

## Acceptance criteria (M9)
- [x] Multi-worker safe goal claiming (`FOR UPDATE SKIP LOCKED`) — no double execution
- [x] Goal atomically flipped to `running` in the claim transaction
- [x] Crash-safe failure marking + worker keeps running
- [x] Scheduler daemon thread (`start()`), cron matcher verified

## What was built
- `app/workers/orchestrator.py::claim_next_goal` — atomic claim via
  `SELECT … FOR UPDATE SKIP LOCKED` + status flip in the same transaction,
  replacing the race-prone read-then-run approach.
- `tick()` now uses `claim_next_goal`; failure path marks `failed` with error.
- `app/scheduler/service.py::start()` — daemon-thread wrapper around `run_loop`.

## Evidence
- `uv run pytest tests/unit/test_worker.py` → **PASS**
  - claim marks goal `running` and excludes it from the next claim
  - tick completes / fails goals correctly
  - cron matcher (minute/hour/day/month/weekday, `*`, invalid)
