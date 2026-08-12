"""Audit log helper (spec §27)."""

from __future__ import annotations

import logging

from app.models.db import SessionLocal
from app.models.entities import AuditLog

logger = logging.getLogger(__name__)


def log_audit(entity_type: str, entity_id: str, action: str, actor: str = "system", details: dict | None = None) -> None:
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
        logger.exception("audit log write failed: %s %s", entity_type, action)
