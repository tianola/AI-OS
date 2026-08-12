# MILESTONE 05 — Agents, Tools & Tool Loop

**Date:** 2026-08-12
**Status:** ✅ COMPLETE

## Acceptance criteria (M5 / PHASE 2)
- [x] **Role-specialized agents** (Researcher, Architect, Coder, Tester, Reviewer, Judge, Writer) registered by role
- [x] **Tool subsystem** with sandboxed filesystem tools (read/write/list), gated shell + HTTP
- [x] **Agent tool loop** over the real gateway (`TOOL_CALL:`/`TOOL_RESULT` protocol)
- [x] Every tool invocation **persisted to the ToolCall audit table**
- [x] **Sensitive tools require approval** (shell, http_get) → pending `Approval` row, call blocked
- [x] Live verification through the real gateway (read_file → final answer)

## What was built
- `app/agents/registry.py` — role → factory lookup (`get_agent`, `available_roles`).
- `app/agents/roles.py` — specialized role agents (cast table, base behavior).
- `app/agents/base/__init__.py` — upgraded `AgentBase`:
  - tool protocol: model emits `TOOL_CALL: {"name","args"}`, agent executes, feeds
    back `TOOL_RESULT: <output>`, loops until final answer (bounded by
    `settings.max_tool_calls`).
  - malformed JSON → `TOOL_RESULT: MALFORMED_TOOL_CALL` retry (no infinite loop).
  - sensitive tool gating via `app/approvals/service.py`.
- `app/tools/` — `base.py` (Tool ABC, ToolResult, `record_tool_call`), `filesystem.py`
  (sandboxed read_file/write_file/list_dir, gated run_shell/http_get), `registry.py`.
- `app/approvals/service.py` — approval gate: autonomy off → always gate;
  explicit `Permission` grant → allow; otherwise persist pending Approval + block.
- Orchestrator passes `workspace`, `run_id`, `project_id`, `memory_context` into agents.

## Evidence
- `uv run pytest tests/unit/test_tools.py tests/unit/test_agent_tools.py` → **PASS**
- Live tool loop (`scripts/live_tool_loop.py`): coder read `message.txt` via
  `read_file`, answered `The secret number is 42.` → **PASS**
- Sensitive `run_shell` blocked + recorded (`APPROVAL_REQUIRED`), Approval row persisted.

## Notes
- Tools cannot escape the workspace sandbox (path resolution rejects `..` traversal).
- Tool calls are audited in `tool_calls` (arguments + result + status).
