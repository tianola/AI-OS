# MILESTONE 02 — OmniRoute Integration

**Date:** 2026-08-12
**Status:** ✅ COMPLETE (verified live)

## Acceptance criteria (spec §23, M2)
- [x] A **live model call succeeds** through the verified gateway
- [x] ROLE != MODEL preserved (model_router selects by role; gateway does routing)
- [x] Existing OmniRoute/gateway installation NOT modified or restarted

## What was built
- `app/llm/client.py` — OpenAI-compatible streaming client (`stream:true` + SSE parse),
  `chat_json()` with robust JSON extraction, retries with backoff.
- `app/orchestrator/model_router.py` — role → gateway model mapping (`auto/*` smart routing)
  with fallback chain; tiers ≥3 prefer deeper-reasoning models.
- `app/config/settings.py` + `.env` — gateway base URL, key (local only, gitignored),
  default models `auto/best-chat` / `auto/best-reasoning`.

## Verification (real evidence)
- `uv run pytest tests/integration/test_live_gateway.py` — **PASS**
  - live chat returns expected content (model `@cf/zai-org/glm-4.7-flash` / gemma)
  - live `chat_json` returns parsed JSON
  - role selection maps to `auto/*` ids
- Direct tunnel probes: `auto/best-chat`, `auto/best-fast`, `auto/coding` → HTTP 200.
- `openai/*` and `oc/*` provider prefixes → 401/404 (no provider credentials) — documented,
  `auto/*` used instead.

## Key decisions
- Use the gateway as the sole model gateway; never build a second router (spec Rule 2).
- Streaming by default (the gateway streams even without `stream:true`; `stream:false`
  wraps content in `reasoning_content`).
