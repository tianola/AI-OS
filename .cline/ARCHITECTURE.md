# ARCHITECTURE.md

```
HUMAN
  │  goal
  ▼
FastAPI  (app/api)           ── POST /goals, GET /goals/{id}, tasks, runs, approvals, scheduler, health, metrics
  │
  ▼
Director (app/director)      ── classify(goal) → tier(0..4) → build task graph
  │
  ▼
Orchestrator (app/orchestrator, LangGraph)
  │  checkpointed to Postgres (langgraph-checkpoint-postgres) — resumes after restart
  │  graph: plan → tasks → execute → review → judge → PASS/EXECUTE | FAIL/REPLAN → persist → done
  │  limits: max_iterations, max_runtime, max_retries, max_tool_calls, max_tokens, max_cost
  │  approval-pause primitive (app/approvals)
  ▼
Agents (app/agents)          ── role-specialized; ROLE != MODEL
  │
  ▼
Model Router (app/orchestrator/model_router)  ── role → gateway model id (default/omniroute), retry/fallback
  │
  ▼
Gateway (LLM)  http://localhost:60000/v1  (OpenHands Agent Server, OpenAI-compatible) → llm-proxy → model

State: PostgreSQL (SQLAlchemy 2.0 + Alembic) — canonical truth
Queue:  Redis (reserved for scheduler/workers, Phase 2+)
```

Key invariants:
- Orchestration state lives in Postgres, never only in process memory.
- Gateway is treated as replaceable infrastructure; our code only talks OpenAI-compatible `/v1`.
- No unbounded loops: every workflow carries termination limits; terminal states:
  `completed / failed / blocked / waiting_for_human / cancelled`.
- Structured agent output via Pydantic schemas; invalid output → repair/retry.
