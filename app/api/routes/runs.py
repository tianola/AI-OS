"""Run endpoints: trigger orchestration, inspect run results."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.db import get_db
from app.models.entities import AgentRun, Goal
from app.models.schemas import RunOut

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/runs", tags=["runs"])


@router.post("", response_model=RunOut, status_code=202)
def start_run(goal_id: str, db: Session = Depends(get_db)) -> RunOut:
    goal = db.get(Goal, goal_id)
    if goal is None:
        raise HTTPException(status_code=404, detail="goal not found")
    from app.orchestrator.graph import run_goal

    # Kick off the orchestration synchronously in this runtime; long-lived goals
    # are dispatched to workers by the scheduler (M9/M10).
    final = run_goal(goal_id)
    db.refresh(goal)
    return RunOut(
        goal_id=goal_id,
        status=goal.status,
    )


@router.get("")
def list_runs(goal_id: str | None = None, db: Session = Depends(get_db)):
    q = select(AgentRun).order_by(AgentRun.created_at.desc())
    if goal_id:
        from app.models.entities import Task

        task_ids = db.scalars(select(Task.id).where(Task.goal_id == goal_id)).all()
        if task_ids:
            q = q.where(AgentRun.task_id.in_(task_ids))
        else:
            return []
    runs = db.scalars(q).all()
    return [
        {
            "id": r.id,
            "agent_role": r.agent_role,
            "status": r.status,
            "model": r.model,
            "error": r.error,
            "token_usage": r.token_usage,
            "created_at": r.created_at,
        }
        for r in runs
    ]
