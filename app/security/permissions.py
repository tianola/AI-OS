"""Permission checks and audit log (spec §22, §27, M11).

Sensitive actions (external calls, deployments, financial transactions) are
approval-gated. The audit log records every significant mutation.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.db import SessionLocal
from app.models.entities import AuditLog, Permission
from app.config.settings import settings

logger = logging.getLogger(__name__)

SENSITIVE_ACTIONS = {
    "external.call",
    "deploy",
    "financial.transaction",
    "delete.resource",
    "publish",
    "send.message",
    "access.secrets",
}


def is_sensitive(action: str) -> bool:
    return action in SENSITIVE_ACTIONS


def requires_approval(action: str, project_id: str | None = None) -> bool:
    """Approval policy: sensitive actions always gated unless explicitly allowed
    for the project; autonomy disabled => all actions gated."""
    if not settings.autonomy_enabled:
        return True
    if not is_sensitive(action):
        return False
    with SessionLocal() as db:
        row = db.scalar(
            select(Permission).where(
                Permission.project_id == project_id,
                Permission.action == action,
            )
        )
        return not (row is not None and row.allowed)


def audit(entity_type: str, entity_id: str, action: str, actor: str = "system", details: dict[str, Any] | None = None) -> None:
    try:
        with SessionLocal() as db:
            db.add(
                AuditLog(
                    entity_type=entity_type,
                    entity_id=entity_id,
                    action=action,
                    actor=actor,
                    details=details or {},
                )
            )
            db.commit()
    except Exception:  # noqa: BLE001
        logger.exception("audit write failed")
