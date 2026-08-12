# TODO.md

**Updated:** 2026-08-12

- [x] M1 Discovery -> ARCHITECTURE_DISCOVERY.md
- [x] M2 Gateway integration + live verification
- [x] M3 Director + basic orchestration (classify/plan/task-graph/execute/persist)
- [x] M4 Persistent task state + restart/resume tests + FastAPI surface
- [ ] M5 Agents + Tools (filesystem/tool-use interface, agent registry, tool call records)
- [ ] M6 Memory subsystem (short/long-term; context injection into prompts)
- [ ] M7 Scheduler (worker loop; schedule CRUD already in API)
- [ ] M8-9 Workers + Docker Compose runtime (`docker-compose up` full stack)
- [ ] M10-11 Security/approvals (permissions module exists; wire into agents) + hardening
- [ ] M12 Final hardening: README, `.env.example`, CI-ready config, milestone docs

## BLOCKED / UNCERTAIN
- Direct access to `llm-proxy.app.all-hands.dev` (needs `sk-` LiteLLM key) - blocked; use agent-server gateway only.
- Ports 12000/12001 - confirmed not in use; do not depend on them.
- Docker daemon persistence across sandbox restarts — must be re-started manually (`sudo dockerd`).

## DONE
- [x] M1: discovery complete (`docs/ARCHITECTURE_DISCOVERY.md`)
- [x] Scaffolding + `.cline/` memory files
