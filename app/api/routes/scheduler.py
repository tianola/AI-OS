"""Schedule CRUD endpoints (M9)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.db import get_db
from app.models.entities import Schedule
from app.models.schemas import ScheduleCreate, ScheduleOut

router = APIRouter(prefix="/scheduler/jobs", tags=["scheduler"])


@router.post("", response_model=ScheduleOut, status_code=201)
def create_schedule(req: ScheduleCreate, db: Session = Depends(get_db)) -> ScheduleOut:
    sched = Schedule(
        project_id=req.project_id,
        name=req.name,
        cron=req.cron,
        goal_template=req.goal_template,
        enabled=req.enabled,
    )
    db.add(sched)
    db.commit()
    db.refresh(sched)
    return ScheduleOut.model_validate(sched)


@router.get("", response_model=list[ScheduleOut])
def list_schedules(db: Session = Depends(get_db)) -> list[ScheduleOut]:
    return [ScheduleOut.model_validate(s) for s in db.scalars(select(Schedule).order_by(Schedule.created_at))]


@router.delete("/{schedule_id}", status_code=204)
def delete_schedule(schedule_id: str, db: Session = Depends(get_db)) -> None:
    sched = db.get(Schedule, schedule_id)
    if sched is None:
        raise HTTPException(status_code=404, detail="schedule not found")
    db.delete(sched)
    db.commit()
