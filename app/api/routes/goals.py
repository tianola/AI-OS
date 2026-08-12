"""Goal endpoints: create, list, get, plan, run."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.director.director import Director
from app.models.db import get_db
from app.models.entities import Goal
from app.models.schemas import GoalCreate, GoalOut, TaskOut

router = APIRouter(prefix="/goals", tags=["goals"])


@router.post("", response_model=GoalOut, status_code=201)
def create_goal(req: GoalCreate, db: Session = Depends(get_db)) -> GoalOut:
    return Director(db).create_goal(req)


@router.get("", response_model=list[GoalOut])
def list_goals(db: Session = Depends(get_db)) -> list[GoalOut]:
    goals = db.scalars(select(Goal).order_by(Goal.created_at.desc())).all()
    return [GoalOut.model_validate(g) for g in goals]


@router.get("/{goal_id}", response_model=GoalOut)
def get_goal(goal_id: str, db: Session = Depends(get_db)) -> GoalOut:
    goal = Director(db).get_goal(goal_id)
    if goal is None:
        raise HTTPException(status_code=404, detail="goal not found")
    return goal


@router.post("/{goal_id}/plan", response_model=list[TaskOut])
def plan_goal(goal_id: str, db: Session = Depends(get_db)) -> list[TaskOut]:
    goal = db.get(Goal, goal_id)
    if goal is None:
        raise HTTPException(status_code=404, detail="goal not found")
    director = Director(db)
    director.classify_goal(goal)
    tasks = director.plan_goal(goal)
    db.commit()
    return [TaskOut.model_validate(t) for t in tasks]


@router.post("/{goal_id}/run", response_model=GoalOut)
def run_goal(goal_id: str, db: Session = Depends(get_db)) -> GoalOut:
    goal = db.get(Goal, goal_id)
    if goal is None:
        raise HTTPException(status_code=404, detail="goal not found")
    director = Director(db)
    director.classify_goal(goal)
    director.plan_goal(goal)
    goal.status = "running"
    goal.error = None
    db.commit()
    from app.security.audit import log_audit

    log_audit("goal", goal_id, "goal.run")
    db.refresh(goal)
    return GoalOut.model_validate(goal)
