# MILESTONE 11 — Final hardening

**Date:** 2026-08-12
**Status:** ✅ COMPLETE

## Acceptance criteria (M12)
- [x] README documents architecture, API, run commands for the full stack
- [x] `.env.example` complete (gateway, DB, limits, scheduler, security)
- [x] CI-ready: GitHub Actions workflow (postgres service, migrations, pytest)
- [x] `docker compose up --build` = postgres + redis + api + worker
- [x] Milestone reports for M5–M10
- [x] `.cline` continuation protocol updated (CURRENT_STATE / TODO / CHANGELOG / DECISIONS)

## Evidence
- `uv run pytest -q` → **40 passed**
- `docker compose config -q` → valid
- Live gateway tool-loop smoke (`scripts/live_tool_loop.py`) → **PASS**
