"""Orchestrator worker (M7): autonomous loop that picks up created goals,
runs them through the graph, and maintains in-flight tracking.

Serves as the long-running process (`python -m app.workers.run`) and also
drives the cron scheduler when settings.scheduler_enabled is True.
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone

from sqlalchemy import select

from app.config.settings import settings
from app.models.db import SessionLocal
from app.models.entities import Goal

logger = logging.getLogger(__name__)

POLL_SECONDS = 10.0


class OrchestratorWorker:
    """Polls for runnable goals and executes them, one at a time."""

    def __init__(self, poll_seconds: float = POLL_SECONDS) -> None:
        self.poll_seconds = poll_seconds
        self._stop = threading.Event()
        self._running: set[str] = set()
        self._thread: threading.Thread | None = None

    # -- lifecycle ------------------------------------------------------------
    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="orchestrator-worker", daemon=True)
        self._thread.start()
        logger.info("orchestrator worker started (poll=%ss)", self.poll_seconds)

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=self.poll_seconds + 2)

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                self.tick()
            except Exception:  # noqa: BLE001 - worker keeps running
                logger.exception("worker tick failed")
            self._stop.wait(self.poll_seconds)

    # -- core -----------------------------------------------------------------
    def next_goal_id(self) -> str | None:
        """Oldest 'created' goal not already being run (non-claiming)."""
        with SessionLocal() as db:
            goal = db.execute(
                select(Goal)
                .where(Goal.status == "created", Goal.id.notin_(self._running))
                .order_by(Goal.created_at)
                .limit(1)
            ).scalar_one_or_none()
            return goal.id if goal else None

    def claim_next_goal(self) -> str | None:
        """Atomically claim the oldest created goal (FOR UPDATE SKIP LOCKED).

        Safe across multiple worker processes: the row is locked in the same
        transaction that flips it to 'running', so two workers can never pick
        the same goal (M9).
        """
        with SessionLocal() as db:
            goal = db.execute(
                select(Goal)
                .where(Goal.status == "created")
                .order_by(Goal.created_at)
                .limit(1)
                .with_for_update(skip_locked=True)
            ).scalar_one_or_none()
            if goal is None:
                return None
            goal.status = "running"
            goal.started_at = datetime.now(timezone.utc)
            db.commit()
            return goal.id

    def tick(self) -> None:
        goal_id = self.claim_next_goal()
        if not goal_id:
            return
        self._running.add(goal_id)
        logger.info("worker picked up goal %s", goal_id)
        try:
            from app.director.director import Director
            from app.orchestrator.graph import run_goal
            from app.models.db import SessionLocal
            from app.events import Event, emit, GOAL_COMPLETED, GOAL_FAILED

            # First, classify and plan the goal (Director does this)
            with SessionLocal() as db:
                goal = db.get(Goal, goal_id)
                if goal:
                    director = Director(db)
                    director.classify_goal(goal)
                    director.plan_goal(goal)
                    goal.status = "running"
                    goal.error = None
                    db.commit()
                    db.refresh(goal)

            # Then execute the goal through the orchestrator graph
            run_goal(goal_id)
        except Exception:  # noqa: BLE001
            logger.exception("goal %s run failed", goal_id)
            with SessionLocal() as db:
                goal = db.get(Goal, goal_id)
                if goal and goal.status == "running":
                    goal.status = "failed"
                    goal.error = "worker crashed while executing"
                    db.commit()
        finally:
            self._running.discard(goal_id)
