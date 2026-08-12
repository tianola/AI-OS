# DECISIONS.md

| # | Decision | Rationale / Evidence |
|---|---|---|
| 1 | Use the **OpenHands Agent Server** (`http://localhost:60000/v1`) as the model gateway (OmniRoute-equivalent) | No standalone OmniRoute exists in this environment. Agent server exposes verified OpenAI-compatible `/v1/chat/completions` (live calls returned 200). Spec Rule 2: use the actually-installed gateway, don't build a second router. |
| 2 | Do **not** use `llm-proxy.app.all-hands.dev` directly | Requires LiteLLM `sk-` virtual keys we do not hold (401 on probe). The agent server holds the working credential. |
| 3 | Do **not** depend on ports 12000/12001 | Probed: HTTP 502 / nothing listening — they are not real services in this runtime. |
| 4 | Run PostgreSQL 16 + Redis 7 as Docker containers | No native install; Docker daemon available (started manually). Compose file is source of truth. |
| 5 | `ROLE != MODEL` | Our layer reasons in roles (general/coder/omniroute) and maps roles → gateway model ids; the gateway does actual model/provider routing + fallbacks. |
| 6 | Persist orchestration state in **PostgreSQL** (SQLAlchemy + Alembic); use **LangGraph checkpoint postgres** for resumable workflows | Spec §13/§14/§18; required for the Phase 1 acceptance test (goal survives restart). |
| 7 | Build scope: PHASE 0 + PHASE 1 (M2–M4) first, then PHASE 2 (M5–M7) per continued user directive | M1–M4 initially; user then directed continuation. M8+ roadmap in TODO/HANDOFF. |
| 8 | Monolithic-modular layout (`app/` package) | Spec §37; no premature microservices in Phase 1. |
| 9 | Agents use a text `TOOL_CALL:`/`TOOL_RESULT` protocol instead of OpenAI function calling | The gateway returns plain text (streaming verified); a lightweight structured protocol keeps the tool loop gateway-agnostic and auditable. |
| 10 | Sensitive tools (shell/http) are approval-gated; every tool call is recorded in `tool_calls` | Spec §21/§22/§31; `request_approval` blocks unless a `permissions` grant exists or autonomy permits. |
| 11 | Postgres is the worker queue (status `created` + in-flight set), no Redis dependency for correctness | Simplest durable approach; Redis remains available for future pub/sub. |
| 12 | Agent workspaces live under `workspaces/<project|goal>/` and are gitignored | Sandbox boundary for fs tools; path resolution rejects escaping the root. |
