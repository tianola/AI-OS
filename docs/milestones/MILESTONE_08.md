# MILESTONE 08 — Long-Term Memory (summarization)

**Date:** 2026-08-12
**Status:** ✅ COMPLETE

## Acceptance criteria (M8)
- [x] Completed goals distilled into durable `kind="long"` memory records
- [x] Summary generated via the model router (best-effort; never breaks the run)
- [x] Long-term records flow back into `context_for_goal` prompt injection
- [x] `summarize_goal` safe on empty inputs

## What was built
- `app/memory/service.py::summarize_goal(goal_id, tasks)` — compresses task
  outputs into `{summary, sources, goal_id}` and persists `kind="long"`,
  key `goal-summary-<goal_id>`.
- `app/orchestrator/graph.py::_summarize_goal` — called from `_finalize` when a
  goal reaches `completed`; wrapped in try/except so memory failure never
  affects goal status.

## Evidence
- `uv run pytest tests/integration/test_memory.py` → **PASS**
  - summary persisted with kind `long`, retrievable
  - empty tasks → `None` (no-op)
