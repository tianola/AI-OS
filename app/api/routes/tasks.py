"""Task endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.db import get_db
from app.models.entities import AgentRun, Task
from app.models.schemas import TaskOut

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskOut])
def list_tasks(goal_id: str | None = None, db: Session = Depends(get_db)) -> list[TaskOut]:
    q = select(Task).order_by(Task.created_at)
    if goal_id:
        q = q.where(Task.goal_id == goal_id)
    return [TaskOut.model_validate(t) for t in db.scalars(q)]


@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: str, db: Session = Depends(get_db)) -> TaskOut:
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="task not found")
    return TaskOut.model_validate(task)


@router.get("/{task_id}/runs")
def task_runs(task_id: str, db: Session = Depends(get_db)):
    runs = db.scalars(select(AgentRun).where(AgentRun.task_id == task_id).order_by(AgentRun.created_at)).all()
    return [
        {
            "id": r.id,
            "agent_role": r.agent_role,
            "status": r.status,
            "error": r.error,
            "token_usage": r.token_usage,
            "output": r.output_data,
        }
        for r in runs
    ]
