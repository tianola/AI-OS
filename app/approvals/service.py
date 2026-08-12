"""Approval gate (spec §21, §22; M11).

Sensitive operations (shell, network egress, deployment, financial) are routed
through this gate. When autonomy is disabled — or no explicit Permission allows
the action for the project — a pending Approval row is created and the operation
is blocked until a human (or an autonomous policy grant) approves it.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from app.models.db import SessionLocal
from app.models.entities import Approval, Permission

logger = logging.getLogger(__name__)


def _project_allows(project_id: str | None, action: str) -> bool:
    if not project_id:
        return False
    with SessionLocal() as db:
        row = db.query(Permission).filter_by(project_id=project_id, action=action).first()
        return bool(row and row.allowed)


def request_approval(
    project_id: str | None,
    goal_id: str | None,
    action: str,
    reason: str,
) -> tuple[bool, str]:
    """Gate a sensitive action. Returns (allowed, message).

    - autonomy disabled            -> always require approval
    - explicit project permission  -> allow
    - otherwise                    -> create pending Approval, block
    """
    from app.config.settings import settings

    if not settings.autonomy_enabled:
        return False, "autonomy disabled: action requires human approval"

    if _project_allows(project_id, action):
        return True, "permitted by project permission"

    try:
        with SessionLocal() as db:
            db.add(
                Approval(
                    project_id=project_id,
                    goal_id=goal_id,
                    action=action,
                    reason=reason,
                    status="pending",
                    requested_by="system",
                )
            )
            db.commit()
    except Exception:  # noqa: BLE001
        logger.exception("approval request persist failed")
    return False, f"APPROVAL_REQUIRED: {action} ({reason})"


def try_approve_autonomous(project_id: str | None, action: str) -> bool:
    """Autonomous policy hook: allow read-only sensitive tools in autonomy mode
    unless explicitly denied. Extend as policy grows."""
    return _project_allows(project_id, action)
