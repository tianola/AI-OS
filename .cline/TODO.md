# TODO.md

**Updated:** 2026-08-12

- [x] M1 Discovery -> ARCHITECTURE_DISCOVERY.md
- [x] M2 Gateway integration + live verification
- [x] M3 Director + basic orchestration (classify/plan/task-graph/execute/persist)
- [x] M4 Persistent task state + restart/resume tests + FastAPI surface
- [x] M5 Agents + Tools (agent registry, sandboxed fs tools, TOOL_CALL loop, audit, approval gating)
- [x] M6 Memory subsystem (short/project/long; context injection; REST surface)
- [x] M7 Orchestrator worker + scheduler loop + Docker runtime (`docker compose up` api+worker)
- [x] M8: long-term memory (goal summarization → kind='long', context injection)
- [x] M9: worker hardening (FOR UPDATE SKIP LOCKED claim, crash-safe, scheduler thread)
- [x] M10-11: API-key auth, audit log, permission grants, approval gating
- [x] M12 Final hardening: CI workflow, README, .env.example, milestone docs
- [x] M13 Stress & Hardening: DB pool tuning, concurrent execution, stability
- [x] M14 Retry/Backoff/Jitter: exponential backoff, jitter, retryable error classification
- [x] M15 Production Hardening: structlog, JWT auth skeleton, prod config split
- [x] M16 Dashboard & Ops UI: HTMX dashboard, SSE live events, metrics widgets
- [x] LangGraph Postgres checkpointer: durable graph state, fallback to MemorySaver
- [x] Redis pub/sub events: lightweight event bus with channel subscriptions

## Optional follow-ups (not blocking)
- Secret scanning in review pipeline; RBAC/per-user accounts on API; per-goal retries/backoff
  with jitter; Redis pub/sub events; LangGraph Postgres checkpointer swap.

## BLOCKED / UNCERTAIN
- Direct access to `llm-proxy.app.all-hands.dev` (needs `sk-` LiteLLM key) - blocked; use agent-server gateway only.
- Ports 12000/12001 - confirmed not in use; do not depend on them.
- Docker daemon persistence across sandbox restarts — must be re-started manually (`sudo dockerd`).
- GitHub CI needs a reachable gateway for live tests; unit/integration/e2e (stubbed) run without one.

## DONE
- [x] M1: discovery complete (`docs/ARCHITECTURE_DISCOVERY.md`)
- [x] Scaffolding + `.cline/` memory files
- [x] Initial milestone commit `6e6f973` (M1-M4)
