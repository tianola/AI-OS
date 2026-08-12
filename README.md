# AI-OS — Autonomous Multi-Agent AI Operating System

Self-hosted, modular "AI team/company" that accepts a high-level goal, plans it,
decomposes it into a task graph, executes it with role-specialized agents through a
model gateway, verifies results, and persists state so work survives restarts.

**Current build scope: PHASE 1 — Minimal Brain (Milestones M2–M4).**
Phase 2 (multi-agent collaboration, M5+) is out of scope for this build — see `.cline/TODO.md`.

## Architecture (Phase 1)

```
HUMAN → FastAPI (/goals) → Director (classify → tier → task graph)
     → LangGraph orchestrator (checkpointed to Postgres)
     → Agent(s) → model call via gateway (OpenHands Agent Server, OpenAI-compatible)
     → structured result → persisted state (Postgres, Alembic-managed)
     → restart ⇒ state resumes
```

- **Model gateway (OmniRoute-equivalent):** OpenHands Agent Server `http://localhost:60000/v1`
  (OpenAI-compatible; models `openhands_Default`, `openhands_omniroute`). Verified live.
- **PostgreSQL 16** (canonical state) via Docker.
- **Redis 7** (queue/scheduler later) via Docker.

## Quick start

```bash
cp .env.example .env          # then set LLM_API_KEY to the runtime SESSION_API_KEY
make db-up                    # docker compose up -d postgres redis
make setup                    # uv sync (or pip install -e ".[dev]")
make migrate                  # alembic upgrade head
make dev                      # uvicorn app.main:app --reload --port 8080
make test                     # pytest
```

## API (Phase 1)

- `POST /goals` — submit a goal (Director plans it immediately)
- `GET /goals/{id}` — goal + task state
- `POST /tasks`, `GET /tasks/{id}`
- `POST /runs`, `GET /runs/{id}`
- `POST /approvals/{id}/approve|reject`
- `POST /scheduler/jobs`, `GET /scheduler/jobs`, `DELETE /scheduler/jobs/{id}`
- `GET /health`, `GET /metrics`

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
