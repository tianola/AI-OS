# MILESTONE 01 — Discovery (PHASE 0)

**Date:** 2026-08-12
**Status:** ✅ COMPLETE

## Acceptance criteria (spec §40)
- [x] `ARCHITECTURE_DISCOVERY.md` exists and is factual
- [x] No destructive changes performed
- [x] Existing infrastructure identified and preserved

## Findings
- **Repo:** `/workspace/project` — scaffolding + spec archived at `docs/MASTER_BUILD_SPEC.md`.
- **Infrastructure running (preserved):** Docker daemon (`sudo dockerd`), containers
  `ai-os-postgres` (PostgreSQL 5432) and `ai-os-redis` (Redis 6379).
- **Gateway (OmniRoute-equivalent):** OpenHands Agent Server at `http://localhost:60000/v1`,
  fronted by an ngrok tunnel that exposes an OpenAI-compatible API
  (`https://uphill-monument-dedicator.ngrok-free.dev/v1`) with an `auto/*` smart-routing
  catalog (~800 models). Only the `auto/*` models are usable with the available key.
- **Ports 12000/12001:** verified NOT in use for the gateway; do not depend on them.
- **Databases:** PostgreSQL + Redis healthy, `DATABASE_URL` and `REDIS_URL` configured.
- **Open questions:** tunnel stability over long sessions; model/provider keys for
  non-`auto/*` providers are not available (documented in DECISIONS).

## Deliverable
`docs/ARCHITECTURE_DISCOVERY.md` (existing / new split, integration points, risks).
