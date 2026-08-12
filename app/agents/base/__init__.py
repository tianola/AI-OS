"""Agent base: role system prompts and the executor that calls the gateway.

Agents are lightweight: they get a role prompt, task context and available
tools, call the gateway (OmniRoute routing handled by model_router), and
return a structured AgentResult. No second router is built here (spec Rule 2).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from app.orchestrator.model_router import get_router

logger = logging.getLogger(__name__)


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
    """Executor agent: role prompt + task -> gateway call -> AgentResult."""

    def __init__(self, role: str) -> None:
        self.role = role
        self.router = get_router()

    def run(
        self,
        task_id: str,
        goal_title: str,
        task_title: str,
        description: str = "",
        input_artifacts: dict | None = None,
        max_tokens: int | None = None,
    ) -> AgentResult:
        system = role_prompt(self.role)
        user = (
            f"Goal: {goal_title}\n"
            f"Task: {task_title}\n"
            f"Description: {description or '—'}\n"
            f"Input artifacts: {(input_artifacts or {}) or '—'}\n\n"
            "Return your final answer in plain text, concise and complete."
        )
        try:
            result = self.router.chat(
                [{"role": "system", "content": system}, {"role": "user", "content": user}],
                role=self.role,
                tier=3 if self.role in ("coder", "tester", "reviewer", "judge") else 0,
                max_tokens=max_tokens,
            )
            return AgentResult(
                role=self.role,
                task_id=task_id,
                content=result.content,
                token_usage=result.usage,
            )
        except Exception as exc:  # noqa: BLE001 - agent failure is a result, not a crash
            logger.exception("agent %s failed on task %s", self.role, task_id)
            return AgentResult(role=self.role, task_id=task_id, error=str(exc))
