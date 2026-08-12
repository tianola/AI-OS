# TODO.md

**Updated:** 2026-08-12

- [x] M1 Discovery -> ARCHITECTURE_DISCOVERY.md
- [x] M2 Gateway integration + live verification
- [x] M3 Director + basic orchestration (classify/plan/task-graph/execute/persist)
- [x] M4 Persistent task state + restart/resume tests + FastAPI surface
- [x] M5 Agents + Tools (agent registry, sandboxed fs tools, TOOL_CALL loop, audit, approval gating)
- [x] M6 Memory subsystem (short/project/long; context injection; REST surface)
- [x] M7 Orchestrator worker + scheduler loop + Docker runtime (`docker compose up` api+worker)
- [ ] M8: long-term memory (summarization over project history)
- [ ] M9: scheduler/worker productionization (retries, backoff, per-goal locks)
- [ ] M10-11: security wiring depth (secret detection, RBAC auth on API) + hardening
- [ ] M12 Final hardening: CI green, README/.env.example complete, milestone docs

## BLOCKED / UNCERTAIN
- Direct access to `llm-proxy.app.all-hands.dev` (needs `sk-` LiteLLM key) - blocked; use agent-server gateway only.
- Ports 12000/12001 - confirmed not in use; do not depend on them.
- Docker daemon persistence across sandbox restarts — must be re-started manually (`sudo dockerd`).
- GitHub CI needs a reachable gateway for live tests; unit/integration/e2e (stubbed) run without one.

## DONE
- [x] M1: discovery complete (`docs/ARCHITECTURE_DISCOVERY.md`)
- [x] Scaffolding + `.cline/` memory files
- [x] Initial milestone commit `6e6f973` (M1-M4)
