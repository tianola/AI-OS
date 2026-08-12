# HANDOFF.md

**To the next session/agent — read first, then `.cline/CURRENT_STATE.md` and `.cline/TODO.md`.**

## What exists
- Spec: `docs/MASTER_BUILD_SPEC.md`. Discovery: `docs/ARCHITECTURE_DISCOVERY.md`.
- Gateway (verified live): `http://localhost:60000/v1` — OpenAI-compatible.
  Auth: `Authorization: Bearer <SESSION_API_KEY>` (runtime env; fallback recorded in discovery).
  Models: `openhands_Default`, `openhands_omniroute`.
- Docker daemon started manually (`sudo dockerd`); containers `ai-os-postgres`/`ai-os-redis` up
  (ports 5432/6379). Postgres creds: `aios` / `aios-dev-password` / db `aios`.
- Scaffolding only — no application code yet. **No commits yet.**

## Exact next actions (resume here)
1. Finish scaffolding validation: `uv sync`, `docker compose config`, `alembic` bootstrap.
2. Step 3 — SQLAlchemy entities + Alembic initial migration; `alembic upgrade head`.
3. Step 4 (M2) — `app/llm/client.py` + `app/orchestrator/model_router.py`; test = live call via gateway.
4. Steps 5–8 (M3/M4) — schemas/events, Director, LangGraph graph, FastAPI API.
5. Step 9 — E2E + restart/resume acceptance tests.
6. Step 10–11 — milestone reports M1–M4, `.cline` updates, clean `milestone:` git commit, STOP.

## Warnings
- Do NOT try to use `llm-proxy.app.all-hands.dev` directly (no `sk-` key).
- Do NOT depend on ports 12000/12001 (not in use).
- Docker daemon is NOT persistent across sandbox restarts — re-run `sudo dockerd` if needed,
  then `docker compose up -d`.
- Keep `ROLE != MODEL`; keep gateway as the only provider-routing layer.
- Scope is locked to Phase 1 (M2–M4). Do not start M5+.
