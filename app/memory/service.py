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

    def summarize_goal(self, goal_id: str, tasks: list[dict]) -> dict | None:
        """Distill a completed goal into a 'long' memory record (M8).

        Uses the gateway (via the model router) to compress task outputs into a
        durable project/goal summary, stored with kind='long'. Returns the stored
        content or None on failure (best-effort, never breaks the run).
        """
        if not tasks:
            return None
        from app.orchestrator.model_router import get_router

        transcript = "\n".join(
            f"- [{t.get('role')}] {t.get('title')}: {str(t.get('output'))[:600]}"
            for t in tasks
        )
        router = get_router()
        try:
            result = router.chat(
                [
                    {
                        "role": "system",
                        "content": (
                            "You compress completed work into a durable, "
                            "concise project-memory entry: decisions, key facts, "
                            "gotchas, and open follow-ups."
                        ),
                    },
                    {"role": "user", "content": f"Goal: {goal_id}\nWork:\n{transcript}"},
                ],
                role="analyst",
                tier=0,
                max_tokens=1024,
            )
        except Exception:  # noqa: BLE001
            logger.exception("goal summarization failed (goal %s)", goal_id)
            return None

        summary = {
            "summary": result.content,
            "sources": [t.get("title") for t in tasks[:20]],
            "goal_id": goal_id,
        }
        self.save(
            MemoryRecord(
                goal_id=goal_id,
                kind="long",
                key=f"goal-summary-{goal_id}",
                content=summary,
            )
        )
        self.db.commit()
        return summary
