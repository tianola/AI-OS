# CHANGELOG.md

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
