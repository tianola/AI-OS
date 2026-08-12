# AI-OS — Autonomous Multi-Agent AI Operating System

Self-hosted, modular "AI team/company" that accepts a high-level goal, plans it,
decomposes it into a task graph, executes it with role-specialized agents through a
model gateway, verifies results, and persists state so work survives restarts.

**Build status: PHASE 1 — Minimal Brain (M2–M4) ✅ + PHASE 2 collaboration (M5–M7) ✅.**
Remaining: M8+ (long-term memory, hard security wiring, hardening) — see `.cline/TODO.md`.

## Architecture

```
HUMAN → FastAPI (/goals) → Director (classify → tier → task graph)
     → LangGraph orchestrator (checkpointed to Postgres)
     → role agents (researcher/architect/coder/tester/reviewer/judge/…)
        └─ tool loop: TOOL_CALL/TOOL_RESULT → sandboxed tools (fs, shell*, http*)
     → model call via gateway (OpenHands Agent Server, OpenAI-compatible)
     → memory context injected (short/project/long) + approvals for sensitive ops
     → structured result → persisted state (Postgres, Alembic-managed)
     → restart ⇒ state resumes
```

\* shell/http are approval-gated (sensitive). Every tool call is audited in `tool_calls`.

- **Model gateway (OmniRoute-equivalent):** OpenHands Agent Server `http://localhost:60000/v1`
  (OpenAI-compatible; models `openhands_Default`, `openhands_omniroute`). Verified live.
- **PostgreSQL 16** (canonical state) via Docker.
- **Redis 7** (queue/scheduler later) via Docker.

## Quick start

```bash
cp .env.example .env          # then set LLM_BASE_URL / LLM_API_KEY to your gateway
docker compose up -d postgres redis
uv sync                       # or pip install -e ".[dev]"
uv run alembic upgrade head
uv run uvicorn app.api.main:app --port 8000
uv run pytest                 # full test suite
```

## API

- `POST /goals` — submit a goal (Director plans it immediately)
- `GET /goals/{id}` — goal + task state
- `POST /tasks`, `GET /tasks/{id}`
- `POST /runs`, `GET /runs/{id}` — run a goal through the graph
- `POST /approvals/{id}/approve|reject`
- `POST /scheduler/jobs`, `GET /scheduler/jobs`, `DELETE /scheduler/jobs/{id}`
- `GET|POST /projects/{id}/memory`, `GET /projects/{id}/artifacts`,
  `GET|POST /projects/{id}/permissions`
- `GET /health`, `GET /metrics`

## Run

```bash
cp .env.example .env          # set LLM_BASE_URL + LLM_API_KEY to your gateway
docker compose up -d postgres redis
uv sync                       # or pip install -e ".[dev]"
uv run alembic upgrade head
uv run uvicorn app.api.main:app --port 8000   # API
uv run python -m app.workers.run --poll 10     # autonomous worker (optional)
# full stack:
docker compose up --build     # postgres + redis + api + worker
```

Docs: `docs/MASTER_BUILD_SPEC.md` (authoritative spec), `docs/ARCHITECTURE_DISCOVERY.md`,
`docs/milestones/` (milestone reports), `.cline/` (project memory / continuation protocol).

## Project structure

```
app/            api, director, orchestrator, llm, agents, models, events,
                memory, scheduler, security, approvals, workers, config
migrations/     Alembic
tests/          unit / integration / e2e
docs/           spec + reports
.cline/         persistent project memory
```
