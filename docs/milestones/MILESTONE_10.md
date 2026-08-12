# MILESTONE 10-11 — Security & approvals wiring

**Date:** 2026-08-12
**Status:** ✅ COMPLETE

## Acceptance criteria (M10-11)
- [x] Optional API bearer-token auth (all endpoints; `/health` + `/metrics` open)
- [x] Constant-time token comparison (`hmac.compare_digest`)
- [x] Permission grant/revoke REST surface (`POST /projects/{id}/permissions`)
- [x] Sensitive actions approval-gated; autonomy setting honored
- [x] Audit log written on goal create/run and approval decisions

## What was built
- `app/security/api_auth.py` — `require_api_key` (Bearer or `X-API-Key`),
  wired as a middleware in `create_app()` only when `settings.api_key` is set.
- `app/security/audit.py` — `log_audit(entity_type, entity_id, action, actor, details)`
  persisted to `audit_log`.
- Audit calls: `Director.create_goal` (`goal.created`), goals route
  (`goal.run`), approvals route (`approval.approved`).
- `POST /projects/{id}/permissions` — create/update `Permission` rows.
- Settings: `api_key`, `workspace_root` (+ `.env.example`).

## Evidence
- `uv run pytest tests/integration/test_security.py` → **PASS**
  - permission grant via API → sensitive tool allowed
  - revoked permission → `APPROVAL_REQUIRED`
  - API key: 401 without token, 200 with `X-API-Key` / `Bearer`, `/health` open
  - audit row present after goal creation
