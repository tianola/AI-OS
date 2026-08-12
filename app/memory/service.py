"""Memory service (spec §44-46, M8): short/project/long-term records.

Memories are persisted to PostgreSQL. Retrieval supports scoping by project,
goal, kind and key prefix so the orchestrator can inject relevant context into
agent prompts.
"""

from __future__ import annotations

import logging
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Memory
from app.models.schemas import MemoryRecord

logger = logging.getLogger(__name__)


class MemoryService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def save(self, record: MemoryRecord) -> Memory:
        memory = Memory(
            project_id=record.project_id,
            goal_id=record.goal_id,
            kind=record.kind,
            key=record.key,
            content=record.content,
        )
        self.db.add(memory)
        self.db.flush()
        return memory

    def search(
        self,
        project_id: str | None = None,
        goal_id: str | None = None,
        kind: str | None = None,
        prefix: str | None = None,
        limit: int = 20,
    ) -> list[Memory]:
        q = select(Memory).order_by(Memory.created_at.desc()).limit(limit)
        if project_id:
            q = q.where(Memory.project_id == project_id)
        if goal_id:
            q = q.where(Memory.goal_id == goal_id)
        if kind:
            q = q.where(Memory.kind == kind)
        if prefix:
            q = q.where(Memory.key.like(f"{prefix}%"))
        return list(self.db.scalars(q))

    def context_for_goal(self, goal_id: str) -> list[dict]:
        """Compacted context injected into agent prompts for a goal."""
        records = self.search(goal_id=goal_id, limit=10)
        return [
            {"key": m.key, "kind": m.kind, "content": m.content}
            for m in records
        ]
