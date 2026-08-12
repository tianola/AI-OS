"""Internal event vocabulary and lightweight event helpers (spec §26)."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)

# Event names (vocabulary)
GOAL_CREATED = "goal.created"
GOAL_CLASSIFIED = "goal.classified"
GOAL_PLANNED = "goal.planned"
GOAL_STARTED = "goal.started"
GOAL_COMPLETED = "goal.completed"
GOAL_FAILED = "goal.failed"
GOAL_CANCELLED = "goal.cancelled"

TASK_CREATED = "task.created"
TASK_STARTED = "task.started"
TASK_COMPLETED = "task.completed"
TASK_FAILED = "task.failed"
TASK_BLOCKED = "task.blocked"
TASK_RETRYING = "task.retrying"

RUN_STARTED = "run.started"
RUN_FINISHED = "run.finished"
AGENT_STARTED = "agent.started"
AGENT_FINISHED = "agent.finished"

REVIEW_COMPLETED = "review.completed"
DECISION_MADE = "decision.made"

APPROVAL_REQUIRED = "approval.required"
WORKFLOW_PAUSED = "workflow.paused"
WORKFLOW_RESUMED = "workflow.resumed"

MEMORY_SAVED = "memory.saved"
SCHEDULE_TRIGGERED = "schedule.triggered"


@dataclass
class Event:
    name: str
    goal_id: str | None = None
    task_id: str | None = None
    run_id: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


def emit(event: Event) -> None:
    """Publish an event. Currently logs; extensible to a queue/bus (M9)."""
    logger.info("event %s goal=%s task=%s run=%s payload=%s",
                event.name, event.goal_id, event.task_id, event.run_id, event.payload)
