# MILESTONE 06 — Persistent Memory

**Date:** 2026-08-12
**Status:** ✅ COMPLETE

## Acceptance criteria (M6 / PHASE 2)
- [x] Short / project / long-term memory persisted in PostgreSQL (`memories`)
- [x] Memory context **injected into agent prompts** during orchestration
- [x] REST surface: `GET|POST /projects/{id}/memory` (+ search by kind)
- [x] Artifacts listing: `GET /projects/{id}/artifacts`

## What was built
- `app/memory/service.py` — `save` (upsert by kind+key), `search` (filter by
  project/goal/kind), `context_for_goal` (compact context for prompt injection).
- `app/api/routes/projects.py` — project-scoped endpoints:
  - `GET/POST /projects/{id}/memory`
  - `GET /projects/{id}/artifacts`
  - `GET/POST /projects/{id}/permissions`
- Orchestrator `_memory_context()` pulls goal-scoped memory and injects it into
  every agent's prompt (`Relevant memory:` block).

## Evidence
- `uv run pytest tests/integration/test_memory.py` → **PASS**
  - service save → search → context round-trip
  - API create + list + kind-filter round-trip (real Postgres)

## Notes
- `kind` is `short | project | long`; long-term summarization can ride on top of
  `context_for_goal` (project+goal scoping).
