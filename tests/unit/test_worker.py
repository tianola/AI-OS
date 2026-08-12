"""Orchestrator worker + scheduler service unit tests (no gateway)."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.models.db import SessionLocal
from app.models.entities import Goal
from app.scheduler.service import _match_cron
from app.workers.orchestrator import OrchestratorWorker


@pytest.fixture
def clean_goals():
    """Worker tests are global-state sensitive: reset all goals first."""
    with SessionLocal() as db:
        db.query(Goal).delete()
        db.commit()


def _goal(title: str, status: str = "created") -> Goal:
    with SessionLocal() as db:
        goal = Goal(title=title, status=status)
        db.add(goal)
        db.commit()
        db.refresh(goal)
        return goal


def test_next_goal_picks_oldest_created(clean_goals):
    first = _goal("first")
    second = _goal("second")
    worker = OrchestratorWorker()
    assert worker.next_goal_id() == first.id
    # status != created -> not picked
    with SessionLocal() as db:
        db.get(Goal, second.id).status = "running"
        db.commit()
    assert worker.next_goal_id() == first.id


def test_tick_runs_goal_and_marks_completed(clean_goals, monkeypatch):
    goal = _goal("tick-me")
    calls: list[str] = []

    def fake_run_goal(goal_id: str, thread_id: str | None = None):
        calls.append(goal_id)
        with SessionLocal() as db:
            db.get(Goal, goal_id).status = "completed"
            db.commit()
        return {"goal_id": goal_id}

    monkeypatch.setattr("app.orchestrator.graph.run_goal", fake_run_goal)
    OrchestratorWorker().tick()
    assert calls == [goal.id]
    with SessionLocal() as db:
        assert db.get(Goal, goal.id).status == "completed"


def test_tick_handles_crash(clean_goals, monkeypatch):
    goal = _goal("crash-me")

    def boom(goal_id: str, thread_id: str | None = None):
        raise RuntimeError("gateway down")

    monkeypatch.setattr("app.orchestrator.graph.run_goal", boom)
    OrchestratorWorker().tick()
    with SessionLocal() as db:
        assert db.get(Goal, goal.id).status == "failed"


def test_claim_next_goal_marks_running(clean_goals):
    goal = _goal("claim-me")
    claimed = OrchestratorWorker().claim_next_goal()
    assert claimed == goal.id
    with SessionLocal() as db:
        assert db.get(Goal, goal.id).status == "running"
    # nothing left to claim
    assert OrchestratorWorker().claim_next_goal() is None


def test_cron_matcher():
    now = datetime(2026, 8, 12, 10, 30, tzinfo=timezone.utc)
    assert _match_cron("30 10 12 8 *", now)
    assert _match_cron("* * * * *", now)
    assert not _match_cron("0 10 12 8 *", now)  # minute mismatch
    assert not _match_cron("bad cron", now)
