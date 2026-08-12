"""Pydantic schemas for structured agent output and API contracts (spec §34, §26).

Validation rule: model output is validated against these schemas; invalid output
is sent back for repair/retry rather than accepted.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Goals / tasks
# ---------------------------------------------------------------------------


class GoalCreate(BaseModel):
    title: str = Field(min_length=3, max_length=512)
    description: str | None = None
    project_id: str | None = None


class GoalOut(ORMModel):
    id: str
    project_id: str | None
    title: str
    description: str | None
    status: str
    tier: int
    complexity: dict[str, Any]
    plan: dict[str, Any]
    error: str | None
    created_at: datetime
    updated_at: datetime


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=512)
    description: str | None = None
    role: str = "analyst"
    priority: int = 0
    depends_on: list[str] = Field(default_factory=list)


class TaskOut(ORMModel):
    id: str
    goal_id: str
    parent_id: str | None
    title: str
    description: str | None
    role: str
    status: str
    priority: int
    input_artifacts: dict[str, Any]
    output_artifacts: dict[str, Any]
    retry_count: int
    max_retries: int
    failure_reason: str | None
    verification_state: str | None
    created_at: datetime


# ---------------------------------------------------------------------------
# Structured agent results
# ---------------------------------------------------------------------------


class TaskResult(BaseModel):
    """What an executor agent must return for a task."""

    task_id: str
    summary: str = ""
    output: Any = None
    artifacts: dict[str, Any] = Field(default_factory=dict)
    test_results: list[TestResultOut] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    error: str | None = None
    status: Literal["success", "failed", "blocked"] = "success"


class TestResultOut(BaseModel):
    test_name: str
    status: Literal["passed", "failed", "error", "skipped"]
    output: str | None = None
    duration_ms: int | None = None


class AgentResult(BaseModel):
    """Result of one agent execution (one role on one task)."""

    role: str
    task_id: str
    content: str = ""
    structured: dict[str, Any] = Field(default_factory=dict)
    artifacts: dict[str, Any] = Field(default_factory=dict)
    token_usage: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


# ---------------------------------------------------------------------------
# Review / decision
# ---------------------------------------------------------------------------


class ReviewIn(BaseModel):
    goal_id: str
    run_id: str | None = None
    reviewer_role: str = "reviewer"
    verdict: Literal["pass", "fail", "needs_work"]
    score: float | None = Field(default=None, ge=0.0, le=1.0)
    comments: str | None = None


class ReviewOut(ReviewIn):
    id: str
    created_at: datetime


class DecisionOut(BaseModel):
    goal_id: str
    judge_role: str = "judge"
    decision: Literal["pass", "fail", "retry", "replan"]
    reason: str | None = None


# ---------------------------------------------------------------------------
# Approval / permissions
# ---------------------------------------------------------------------------


class ApprovalRequest(BaseModel):
    project_id: str | None = None
    goal_id: str | None = None
    action: str
    reason: str | None = None


class ApprovalOut(ORMModel):
    id: str
    project_id: str | None
    goal_id: str | None
    action: str
    reason: str | None
    status: str
    requested_by: str
    decided_by: str | None
    decided_at: datetime | None
    created_at: datetime


# ---------------------------------------------------------------------------
# Memory / schedule
# ---------------------------------------------------------------------------


class MemoryRecord(BaseModel):
    project_id: str | None = None
    goal_id: str | None = None
    kind: Literal["short", "project", "long"] = "project"
    key: str = Field(min_length=1, max_length=255)
    content: dict[str, Any] = Field(default_factory=dict)


class ScheduleCreate(BaseModel):
    project_id: str | None = None
    name: str = Field(min_length=1, max_length=255)
    cron: str = Field(min_length=3, max_length=64)
    goal_template: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True


class ScheduleOut(ORMModel):
    id: str
    project_id: str | None
    name: str
    cron: str
    goal_template: dict[str, Any]
    enabled: bool
    last_run_at: datetime | None
    created_at: datetime


# ---------------------------------------------------------------------------
# Runs / orchestration API
# ---------------------------------------------------------------------------


class RunRequest(BaseModel):
    goal_id: str
    max_iterations: int | None = None
    require_approval: bool | None = None


class RunOut(BaseModel):
    run_id: str = Field(default_factory=_uuid)
    goal_id: str
    status: str = "queued"
    created_at: datetime = Field(default_factory=_now)


class HealthOut(BaseModel):
    status: str
    database: str
    redis: str
    gateway: str
    version: str = "0.1.0"


class MetricsOut(BaseModel):
    goals_total: int
    goals_completed: int
    goals_failed: int
    tasks_total: int
    tasks_completed: int
    runs_total: int
    token_usage_total: dict[str, int] = Field(default_factory=dict)
    cost_usd_total: float = 0.0


class GoalRunEnvelope(BaseModel):
    """Combined view returned after a goal run."""

    goal: GoalOut
    tasks: list[TaskOut]
    decision: DecisionOut | None = None
    approvals_required: list[ApprovalOut] = Field(default_factory=list)


class DeployRequest(BaseModel):
    """Director classification output (spec §6)."""

    complexity: Literal["trivial", "simple", "medium", "complex", "large"]
    domain: list[str] = Field(default_factory=list)
    tools_required: list[str] = Field(default_factory=list)
    risk_level: Literal["low", "medium", "high"] = "low"
    estimated_tokens: int = 0
    needs_verification: bool = True
    needs_multi_viewpoint: bool = False
    needs_code_execution: bool = False
    needs_human_approval: bool = False
    tier: int = 0

    @field_validator("tier")
    @classmethod
    def _tier_bounds(cls, v: int) -> int:
        return max(0, min(4, v))
