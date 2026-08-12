"""Tool abstraction (spec §9, §31): name/description/execute + persisted calls.

Tools are the only way agents touch the outside world (files, HTTP, shell).
Every invocation is recorded in the ToolCall table for auditability.
"""

from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


class ToolError(Exception):
    pass


@dataclass
class ToolResult:
    ok: bool
    output: str
    data: dict = field(default_factory=dict)
    error: str | None = None


class Tool(ABC):
    """A single capability an agent can invoke."""

    name: str = ""
    description: str = ""
    sensitive: bool = False

    @abstractmethod
    def execute(self, args: dict, workspace: str | None = None) -> ToolResult:
        raise NotImplementedError


def record_tool_call(
    run_id: str | None,
    tool_name: str,
    args: dict,
    result_ok: bool,
    output: str,
) -> None:
    """Persist a tool invocation to the ToolCall audit table."""
    from app.models.db import SessionLocal
    from app.models.entities import ToolCall

    try:
        with SessionLocal() as db:
            db.add(
                ToolCall(
                    run_id=run_id,
                    tool_name=tool_name,
                    arguments=args,
                    result={"ok": result_ok, "summary": output[:2000]},
                    status="completed" if result_ok else "failed",
                )
            )
            db.commit()
    except Exception:  # noqa: BLE001 - never let audit failures break execution
        logger.exception("failed to record tool call %s", tool_name)
