# PROJECT_CONTEXT.md

- **Project:** Autonomous Multi-Agent AI OS (AI-OS)
- **Authoritative spec:** `docs/MASTER_BUILD_SPEC.md` (2,220 lines, §0–§60). Original: `/workspace/plun ultraaaa ree.md`.
- **Mission:** accept a high-level goal → classify → plan → task graph → role-specialized agents → verify → judge → persist state/memory; resume after restart; schedule recurring work; human approval gates.
- **Critical rules:** (1) never one uncontrolled change — discovery first; (2) do NOT reinvent OmniRoute — the model gateway is the installed **OpenHands Agent Server** (`http://localhost:60000/v1`, OpenAI-compatible, verified live). `ROLE != MODEL` — our layer picks roles, gateway routes models.
- **Build scope:** PHASE 0 (done) + PHASE 1 → Milestones M2–M4 → **STOP**. No Phase 2 / M5+ implementation in this build.
- **Stack:** FastAPI, PostgreSQL 16 (Docker), Redis 7 (Docker), SQLAlchemy + Alembic, LangGraph (checkpointed), Pydantic v2, httpx.
- **Environment:** Debian 13, Python 3.13, Docker daemon must be started manually (`sudo dockerd`) in this sandbox.
- **Gateway models:** `openhands_Default`, `openhands_omniroute`. Auth: `Bearer <SESSION_API_KEY>` (runtime-provided; configurable via `LLM_API_KEY`).
