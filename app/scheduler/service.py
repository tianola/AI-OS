"""Scheduler service (spec §43, M9): cron-driven goal creation.

A lightweight loop (started by the worker when scheduler_enabled=True) that
checks enabled schedules, fires due ones via the scheduler_cron matcher, and
creates goals from their templates. Uses PostgreSQL as the durable source of
truth so schedules survive restarts.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone

from sqlalchemy import select

from app.config.settings import settings
from app.models.db import SessionLocal
from app.models.entities import Schedule

logger = logging.getLogger(__name__)

POLL_SECONDS = 15.0


def _match_cron(cron: str, now: datetime) -> bool:
    """Tiny cron matcher: `minute hour day month weekday` (all numeric or '*')."""
    parts = cron.split()
    if len(parts) != 5:
        return False
    fields = {
        0: now.minute,
        1: now.hour,
        2: now.day,
        3: now.month,
        4: now.isoweekday() % 7,  # 0=Sunday
    }
    for i, part in enumerate(parts):
        if part == "*":
            continue
        try:
            if int(part) != fields[i]:
                return False
        except ValueError:
            return False
    return True


class SchedulerService:
    def __init__(self, poll_seconds: float = POLL_SECONDS) -> None:
        self.poll_seconds = poll_seconds
        self._running = False

    def check_due(self) -> list[str]:
        """Create goals for due schedules; return created goal ids."""
        from app.director.director import Director
        from app.models.schemas import GoalCreate

        created: list[str] = []
        now = datetime.now(timezone.utc)
        with SessionLocal() as db:
            schedules = db.scalars(
                select(Schedule).where(Schedule.enabled.is_(True))
            ).all()
            for sched in schedules:
                if not _match_cron(sched.cron, now):
                    continue
                template = sched.goal_template or {}
                goal = Director(db).create_goal(
                    GoalCreate(
                        title=template.get("title", sched.name),
                        description=template.get("description"),
                        project_id=sched.project_id,
                    )
                )
                sched.last_run_at = now
                created.append(goal.id)
                logger.info("schedule %s triggered -> goal %s", sched.name, goal.id)
            db.commit()
        return created

    def run_loop(self) -> None:
        self._running = True
        logger.info("scheduler loop started (poll=%ss)", self.poll_seconds)
        while self._running:
            try:
                self.check_due()
            except Exception:  # noqa: BLE001
                logger.exception("scheduler tick failed")
            time.sleep(self.poll_seconds)

    def start(self) -> None:
        if self._running:
            return
        import threading

        self._thread = threading.Thread(target=self.run_loop, name="scheduler", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False


def scheduler_enabled() -> bool:
    return settings.scheduler_enabled
