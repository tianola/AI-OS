# CURRENT_STATE.md

**Updated:** 2026-08-12

| Item | Status |
|---|---|
| PHASE 0 - Discovery | DONE (M1) |
| PHASE 1 - Minimal Brain (M2-M4) | DONE - full test suite + live-gateway verification |
| M2 - Gateway integration | DONE (live calls, ROLE != MODEL, no second router) |
| M3 - Director + basic orchestration | DONE (classify/plan/task graph/agents/persist) |
| M4 - Persistent task state | DONE (restart/resume tests pass; FastAPI surface) |
| M5 - Agents + Tools + tool loop | DONE (registry, sandboxed fs tools, TOOL_CALL protocol, audit, approval gating, live tool-loop PASS) |
| M6 - Memory subsystem | DONE (short/project/long persisted; context injection; /projects/{id}/memory) |
| M7 - Worker + scheduler + Docker | DONE (OrchestratorWorker, CLI, scheduler thread, Dockerfile + compose api/worker) |
| M8 - Long-term memory | DONE (goal summarization → kind='long', injected back into context) |
| M9 - Worker hardening | DONE (FOR UPDATE SKIP LOCKED claim; crash-safe; scheduler thread) |
| M10-11 - Security | DONE (optional API-key auth, audit log, permission grant API, approval gating) |
| M12 - Hardening | DONE (README, .env.example, CI workflow, docker full stack, milestone docs) |

**Infrastructure running (preserved):**
- Docker daemon; containers: `ai-os-postgres` (5432), `ai-os-redis` (6379)
- Gateway (OmniRoute-equivalent): OpenHands Agent Server `http://localhost:60000/v1` +
  ngrok tunnel `https://uphill-monument-dedicator.ngrok-free.dev/v1` (verified live; key in local `.env`).

**Tests:** 40 passing (`uv run pytest -q`). Live gateway tests enabled when `.env` has a key.
Live smoke: tool-loop PASS, full live E2E PASS (goal → completed → long memory).

**Git:** all milestones committed:
- `6e6f973` M1-M4 · `9f10add` M5-M7 · `5c30f25` M8-M12 · `70a3d12` summarization fix
