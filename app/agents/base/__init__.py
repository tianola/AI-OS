"""Agent base: role system prompts and the executor that calls the gateway.

Agents are lightweight: they get a role prompt, task context, memory context
and available tools, call the gateway (OmniRoute routing handled by
model_router), may iterate over tool calls (TOOL_CALL/TOOL_RESULT protocol),
and return a structured AgentResult. No second router is built here (spec Rule 2).
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field

from app.config.settings import settings
from app.orchestrator.model_router import get_router

logger = logging.getLogger(__name__)

TOOL_CALL_RE = re.compile(r"TOOL_CALL:\s*")


@dataclass
class AgentResult:
    role: str
    task_id: str
    content: str = ""
    structured: dict = field(default_factory=dict)
    artifacts: dict = field(default_factory=dict)
    token_usage: dict = field(default_factory=dict)
    error: str | None = None


ROLE_PROMPTS: dict[str, str] = {
    "director": (
        "You are the Director. You plan, decompose and dispatch work. You do NOT "
        "do the implementation yourself. Provide a concise structured plan."
    ),
    "planner": (
        "You are the Planner. Break the goal into ordered, verifiable steps with "
        "clear acceptance criteria. Be specific and minimal."
    ),
    "researcher": (
        "You are the Researcher. Gather relevant facts, constraints and context. "
        "Return concrete findings with sources where possible."
    ),
    "architect": (
        "You are the Architect. Define the technical approach: components, data "
        "flow, interfaces and risks. Keep it actionable."
    ),
    "coder": (
        "You are the Coder. Write clean, working code/files that satisfy the "
        "acceptance criteria. Prefer the simplest correct solution."
    ),
    "tester": (
        "You are the Tester. Verify the work with real checks/tests. Report "
        "exact pass/fail evidence; never claim success without running tests."
    ),
    "reviewer": (
        "You are the Reviewer. Inspect the work for correctness, quality, "
        "security and test coverage. Give a pass/fail verdict with reasons."
    ),
    "security_reviewer": (
        "You are the Security Reviewer. Audit for secrets, injection, auth "
        "issues and unsafe operations. Verdict pass/fail with specifics."
    ),
    "analyst": (
        "You are the Analyst. Produce a clear, accurate, well-structured answer "
        "to the task at hand."
    ),
    "judge": (
        "You are the Judge. Decide PASS (execute/accept) or FAIL (replan/retry) "
        "based strictly on the evidence: tests, reviews and results. Output JSON "
        '{"decision": "pass"|"fail"|"retry"|"replan", "reason": "..."}.'
    ),
    "writer": (
        "You are the Writer. Produce polished, clear, well-organized text "
        "deliverables for the given task."
    ),
    "executor": (
        "You are the Executor. Complete the assigned task fully and report the "
        "outcome with evidence."
    ),
}


def role_prompt(role: str) -> str:
    return ROLE_PROMPTS.get(role, ROLE_PROMPTS["executor"])


class AgentBase:
    """Executor agent: role prompt + task (+ memory context) -> gateway call ->
    optional tool loop -> AgentResult."""

    def __init__(self, role: str) -> None:
        self.role = role
        self.router = get_router()

    # -- prompt assembly ------------------------------------------------------
    def build_messages(
        self,
        goal_title: str,
        task_title: str,
        description: str,
        input_artifacts: dict | None,
        memory_context: str | None,
        tools: list[str],
    ) -> list[dict]:
        system = role_prompt(self.role)
        if tools:
            system += (
                "\n\nYou may use these tools: "
                + ", ".join(tools)
                + ".\n"
                "To use a tool, output a single line: TOOL_CALL: {\"name\": \"<tool>\", "
                "\"args\": {...}}\n"
                "Wait for TOOL_RESULT, then continue. Never fabricate tool results. "
                "When done, reply with the final answer (no TOOL_CALL line)."
            )
        user = (
            f"Goal: {goal_title}\n"
            f"Task: {task_title}\n"
            f"Description: {description or '-'}\n"
            f"Input artifacts: {(input_artifacts or {}) or '-'}"
        )
        if memory_context:
            user += f"\n\nRelevant memory:\n{memory_context}"
        user += "\n\nReturn your final answer in plain text, concise and complete."
        return [{"role": "system", "content": system}, {"role": "user", "content": user}]

    # -- tool loop ------------------------------------------------------------
    @staticmethod
    def _extract_tool_calls(content: str) -> list[dict]:
        calls: list[dict] = []
        idx = 0
        while True:
            match = TOOL_CALL_RE.search(content, idx)
            if not match:
                break
            start = match.end()
            depth = 0
            end = None
            for i in range(start, len(content)):
                ch = content[i]
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
            if end is None:
                break
            raw = content[start:end]
            try:
                calls.append(json.loads(raw))
            except json.JSONDecodeError:
                logger.warning("malformed TOOL_CALL payload: %.120s", raw)
            idx = end

        return calls

    def _run_tool(self, call: dict, workspace: str, run_id: str | None, goal_id: str, project_id: str | None) -> str:
        from app.approvals.service import request_approval
        from app.tools.base import record_tool_call
        from app.tools.registry import get_tool

        name = call.get("name", "")
        args = call.get("args", {}) or {}
        tool = get_tool(name)
        if tool is None:
            record_tool_call(run_id, name, args, False, "unknown tool")
            return f"TOOL_RESULT: unknown tool '{name}'"

        if tool.sensitive:
            allowed, message = request_approval(project_id, goal_id, action=f"tool.{name}", reason=name)
            if not allowed:
                record_tool_call(run_id, name, args, False, message)
                return f"TOOL_RESULT: BLOCKED - {message}"

        try:
            result = tool.execute(args, workspace=workspace)
            record_tool_call(run_id, name, args, result.ok, result.output)
            return f"TOOL_RESULT: {result.output}"[:8000]
        except Exception as exc:  # noqa: BLE001
            logger.exception("tool %s failed", name)
            record_tool_call(run_id, name, args, False, str(exc))
            return f"TOOL_RESULT: error - {exc}"

    def run(
        self,
        task_id: str,
        goal_title: str,
        task_title: str,
        description: str = "",
        input_artifacts: dict | None = None,
        max_tokens: int | None = None,
        workspace: str | None = None,
        run_id: str | None = None,
        goal_id: str | None = None,
        project_id: str | None = None,
        memory_context: str | None = None,
        tools: list[str] | None = None,
    ) -> AgentResult:
        from app.tools.registry import tools_for_role

        available_tools = tools if tools is not None else tools_for_role(self.role)
        messages = self.build_messages(
            goal_title, task_title, description, input_artifacts, memory_context, available_tools
        )
        try:
            for _ in range(settings.max_tool_calls):
                result = self.router.chat(
                    messages,
                    role=self.role,
                    tier=3 if self.role in ("coder", "tester", "reviewer", "judge") else 0,
                    max_tokens=max_tokens,
                )
                messages.append({"role": "assistant", "content": result.content})
                calls = self._extract_tool_calls(result.content)
                if calls:
                    for call in calls:
                        tool_result = self._run_tool(call, workspace or "", run_id, goal_id or None, project_id)
                        messages.append({"role": "user", "content": tool_result})
                    continue
                if "TOOL_CALL:" in result.content:
                    # Model announced a tool call but the JSON did not parse:
                    # feed the error back so it can retry (bounded by max_tool_calls).
                    messages.append(
                        {"role": "user", "content": "TOOL_RESULT: MALFORMED_TOOL_CALL - "
                                                    "output valid JSON after TOOL_CALL: or answer directly."}
                    )
                    continue
                return AgentResult(
                    role=self.role,
                    task_id=task_id,
                    content=result.content,
                    token_usage=result.usage,
                )
            return AgentResult(
                role=self.role,
                task_id=task_id,
                content="reached max tool calls; returning last model output.",
                error="max_tool_calls_exceeded",
            )
        except Exception as exc:  # noqa: BLE001 - agent failure is a result, not a crash
            logger.exception("agent %s failed on task %s", self.role, task_id)
            return AgentResult(role=self.role, task_id=task_id, error=str(exc))
