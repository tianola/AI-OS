# CHANGELOG.md

## 2026-08-12 — PHASE 3 (M8–M12): long-term memory, hardening
- **M8:** `MemoryService.summarize_goal` distills completed work into `kind="long"`
  records; wired into graph `_finalize` (best-effort, never breaks the run).
- **M9:** `OrchestratorWorker.claim_next_goal` — atomic `FOR UPDATE SKIP LOCKED`
  claim flips goal to `running` (multi-worker safe). Scheduler `start()` thread.
- **M10–11:** optional API-key middleware (Bearer/`X-API-Key`, constant-time compare,
  health/metrics open); `app/security/audit.py` + audit writes on goal create/run and
  approval decisions; `POST /projects/{id}/permissions` grant/revoke; settings
  `api_key` + `workspace_root`.
- **M12:** GitHub Actions CI (postgres service + alembic + pytest), Dockerfile +
  compose `api`/`worker`, README/.env.example/docs updated.
- **Tests:** 35 → **40 passing** (added summarization, claim, API-key, audit tests).

## 2026-08-12 — PHASE 2 (M5–M7): agents, tools, memory, worker
- **M5 Agents + Tools:** role registry (`get_agent`), sandboxed filesystem tools
  (read/write/list, gated shell/http), `TOOL_CALL`/`TOOL_RESULT` agent loop with
  malformed-call retry, `tool_calls` audit table, approval gate for sensitive tools.
  Live verification: coder agent read a file via the real gateway (PASS).
- **M6 Memory:** `memories` persistence (short/project/long), prompt injection via
  orchestrator `_memory_context`, REST `/projects/{id}/memory|artifacts|permissions`.
- **M7 Worker & runtime:** `OrchestratorWorker` (poll/run/crash-safe), CLI
  `python -m app.workers.run`, scheduler `start()` thread, `Dockerfile`,
  compose `api`+`worker` services.
- **Wiring:** orchestrator passes workspace/run_id/project_id/memory into agents;
  permission grant/revoke API (M11 groundwork); `runs` listing fixed (task-scoped).
- **Tests:** 29 → **35 passing**; new suites: `test_tools`, `test_agent_tools`,
  `test_memory`, `test_worker`, `test_security`.

## 2026-08-12 — Build start (PHASE 0 + scaffolding)
- **PHASE 0 discovery complete (M1):** `docs/ARCHITECTURE_DISCOVERY.md`.
  - Found: no standalone OmniRoute; the installed gateway is the **OpenHands Agent Server**
    (`http://localhost:60000/v1`, OpenAI-compatible; models `openhands_Default`,
    `openhands_omniroute`) — **verified with live chat completions**.
  - Probed and rejected: ports 12000/12001 (502, not in use), `llm-proxy.app.all-hands.dev`
    (needs `sk-` key), `laminar-api.app.all-hands.dev` (no chat endpoint).
  - Started Docker daemon (manual) + `ai-os-postgres` (postgres:16-alpine :5432) +
    `ai-os-redis` (redis:7-alpine :6379) containers.
- **Scaffolding:** archived spec → `docs/MASTER_BUILD_SPEC.md`; created `pyproject.toml`,
  `.env.example`, `.gitignore`, `README.md`, `docker-compose.yml`, `.cline/` memory files.
