# MILESTONE 03 — Director + Basic Orchestration

**Date:** 2026-08-12
**Status:** ✅ COMPLETE

## Acceptance criteria (M3)
- [x] `POST /goals` → classify → plan → task graph → agent run → persisted result (end-to-end)
- [x] Director reasons in **roles**, not models (ROLE != MODEL)
- [x] Adaptive tiering: trivial=1 model … complex=specialists+review+judge

## What was built
- `app/models/schemas.py` — Pydantic contracts: GoalCreate/Out, TaskOut, AgentResult,
  Review, Decision, ApprovalRequest, MemoryRecord, Schedule, DeployRequest.
- `app/events/__init__.py` — event vocabulary (goal.created … workflow.resumed) + `emit`.
- `app/orchestrator/classifier.py` — deterministic, rule-first complexity classifier
  (tier 0–4, risk/approval detection, domain hints).
- `app/orchestrator/task_graph.py` — dependency-ordered task graph per tier
  (architect→coder→tester→reviewer chain for complex goals).
- `app/director/director.py` — create/classify/plan/run-goal persistence logic.
- `app/agents/base/__init__.py` — role prompts + `AgentBase` executor (gateway via router).
- `app/orchestrator/graph.py` — LangGraph loop (plan→execute→plan→finalize), Postgres
  as source of truth, bounded by `max_iterations`.

## Verification
- `tests/unit/test_classifier.py`, `tests/unit/test_task_graph.py` — **PASS**
- `tests/e2e/test_phase1_flow.py` — goal completes end-to-end with persisted
  tasks/runs/decisions — **PASS**
- Live run through the real gateway completed a multi-task goal — **PASS**

## Debugging notes
- Fixed `TaskDependency` ORM ambiguity (two FKs → explicit `foreign_keys`).
- Fixed next-ready-task selection: dep values must be lists, and `done` ids must be
  extracted from Row tuples (string-iteration bug).
