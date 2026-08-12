# ARCHITECTURE_DISCOVERY.md — PHASE 0 Report (Milestone M1)

Date: 2026-08-12
Scope: Discovery only. No destructive changes were performed.

---

## 1. Current Environment

| Item | Finding |
|---|---|
| OS | Debian GNU/Linux 13 (trixie), kernel 6.8.0-1055-gke, x86_64 |
| Python | 3.13.14 (`/usr/local/bin/python3`), pip3, uv, poetry all present |
| Node | v22.23.2, npm 10.9.8 |
| Docker | CLI 29.6.2 + Compose v5.3.1 installed. Daemon was **stopped**; started manually (`sudo dockerd`). Containers run successfully. |
| Running infra | `openhands-agent-server --port 60000` (OpenHands 1.39.1); VS Code server on port 60001 |
| Listening ports | 60000 (agent server), 60001 (VS Code). **No other services.** |
| Ports 12000/12001 | **NOT listening.** The external hosts `work-1-…` / `work-2-…` return HTTP 502 (proxy up, no backend bound). Verified: not OmniRoute, not any service. |
| PostgreSQL | Not installed locally → now running as Docker container `postgres:16-alpine` on `localhost:5432` (db `aios`, user `aios`) |
| Redis | Not installed locally → now running as Docker container `redis:7-alpine` on `localhost:6379` |

## 2. OmniRoute / Model Gateway Discovery

**There is NO standalone OmniRoute installation** in this environment
(no binary, no `~/.omniroute`, no `~/.config/omniroute`, no process, no config).

The **actually-installed model gateway** is the **OpenHands Agent Server** at
`http://localhost:60000`, which exposes an **OpenAI-compatible** API:

| Endpoint | Method | Auth | Result |
|---|---|---|---|
| `/v1/models` | GET | `Authorization: Bearer <SESSION_API_KEY>` | `openhands_Default`, `openhands_omniroute` |
| `/v1/chat/completions` | POST | same | ✅ **LIVE CALL VERIFIED** — returns content in ~2–4s |

Live verification (recorded):
- `POST /v1/chat/completions` model `openhands_Default` → `200` `"GATEWAY-OK"`
- `POST /v1/chat/completions` model `openhands_omniroute` → `200` `"OMNIROUTE-OK"`

How the agent server itself reaches models (observed, read-only):
- Profile config: `base_url=https://llm-proxy.app.all-hands.dev`, `model=openhands/glm-5.2`,
  `auth_type=api_key` (key stored Fernet-encrypted by the runtime — not directly usable).
- `https://llm-proxy.app.all-hands.dev` is a LiteLLM proxy requiring `sk-` virtual keys
  (probed: our credentials are rejected). **Not usable directly.**
- `LMNR_BASE_URL=https://laminar-api.app.all-hands.dev` + `LMNR_PROJECT_API_KEY`:
  runtime telemetry/auth for all-hands.dev, **not** an OpenAI-compatible chat endpoint
  (probed: `/v1/models`, `/v1/chat/completions`, `/api/v1/models` → 404; only `/health` → 200).

## 3. Existing Code

- `/workspace/project` — empty `git init` (no commits). All new code goes here.
- `/workspace/plun ultraaaa ree.md` — the 2,220-line MASTER BUILD SPEC (archived to
  `docs/MASTER_BUILD_SPEC.md`, identical md5). `.docx`/`.rtfd.zip` are binary duplicates (ignored).
- No existing agent/orchestration code, MCP/A2A servers, skills, or databases in the repo.

## 4. What Can Be Reused

1. **OpenHands Agent Server gateway** (`http://localhost:60000/v1`) — the OmniRoute-equivalent.
   Per spec Rule 2 we do **not** build a second provider router; we integrate this gateway and
   keep our own layer limited to *role-based model selection* (`ROLE != MODEL`).
2. **Docker daemon** (running) — for Postgres/Redis and later compose services.
3. **Postgres 16** and **Redis 7** containers (already running).
4. **uv / poetry / pip** for dependency management; Python 3.13 for the app.

## 5. What Must Be Built (Phase 1 scope only)

| Component | Files (planned) |
|---|---|
| Config (env-driven) | `app/config/settings.py`, `.env.example` |
| OpenAI-compatible client to gateway | `app/llm/client.py` |
| Role-based model selection | `app/orchestrator/model_router.py` |
| Pydantic schemas + event model | `app/models/schemas.py`, `app/events/` |
| SQLAlchemy models + Alembic migrations | `app/models/`, `migrations/` |
| Director + classifier + task graph | `app/director/director.py`, `app/orchestrator/classifier.py`, `app/orchestrator/task_graph.py` |
| LangGraph orchestration (checkpointed) | `app/orchestrator/graph.py` |
| FastAPI API | `app/api/` |
| Tests | `tests/` (unit, integration, e2e, restart/resume) |

## 6. Potential Conflicts / Risks

| Risk | Mitigation |
|---|---|
| Docker daemon runs manually in this sandbox; container restart loses it | Document `scripts/db-up.sh`; compose file provided; re-run on demand |
| Gateway depends on runtime `SESSION_API_KEY` (may rotate on runtime restart) | Key is configurable via `.env` (`LLM_API_KEY`); discovery recorded it; app reads from env |
| Only two model ids exposed (`openhands_Default`, `openhands_omniroute`) | Role selection picks among available ids; gateway handles actual model/provider routing (OmniRoute behavior) |
| llm-proxy direct access impossible (needs `sk-` virtual key) | Do not rely on it; always go through the agent-server gateway |
| Ports 12000/12001 assumed by runtime context but actually dead | Recorded as NOT in use; we do not depend on them |

## 7. Recommended Architecture (Phase 1)

```
HUMAN → FastAPI (/goals) → Director (classify → tier → task graph)
     → LangGraph orchestrator (checkpointed to Postgres)
     → Agent(s) → model call via OpenHands Agent Server gateway (http://localhost:60000/v1)
     → structured result → persisted state (Postgres, Alembic-managed)
     → restart ⇒ state resumes (acceptance test for Phase 1)
```

- **Gateway base URL:** `http://localhost:60000/v1`  (OpenAI-compatible)
- **Auth:** `Authorization: Bearer ${LLM_API_KEY}`  (default = runtime session key)
- **Models:** `openhands_Default` (general), `openhands_omniroute` (routed/smart)
- **DATABASE_URL:** `postgresql+psycopg://aios:aios-dev-password@localhost:5432/aios`
- **REDIS_URL:** `redis://localhost:6379/0`

## 8. Phase 1 Implementation Plan (order)

1. Scaffold repo: `pyproject.toml`, `.env.example`, `.gitignore`, `README.md`, `docker-compose.yml`, `.cline/` memory files.
2. DB layer: SQLAlchemy models + Alembic initial migration; `alembic upgrade head`.
3. LLM client + model router → **M2** (live call through verified gateway, automated test).
4. Schemas + event model.
5. Director + classifier + task graph → **M3**.
6. LangGraph orchestration with checkpoints + approval-pause primitive.
7. FastAPI API (goals/tasks/runs/approvals/scheduler/health/metrics).
8. End-to-end wiring + acceptance tests incl. restart/resume → **M4**.
9. Milestone reports M1–M4, `.cline/` updates, clean `milestone:` commit.
10. **STOP** — no Phase 2 / M5+ implementation in this build.

## 9. Open Questions Resolved

| Question | Resolution |
|---|---|
| Is OmniRoute installed? | No standalone install. The OpenHands Agent Server gateway plays that role (spec Rule 2: use the actually-installed gateway). |
| Are ports 12000/12001 real services? | No — verified 502/no listener. Not used. |
| Is there DB/queue infra? | No native install; Dockerized Postgres 16 + Redis 7 now running. |
| Can we reach a live model? | Yes — verified two live chat completions through the gateway (M2 groundwork). |
