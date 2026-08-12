"""Project-scoped endpoints (spec §25): memory + artifacts."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.memory.service import MemoryService
from app.models.db import get_db
from app.models.entities import Artifact, Memory
from app.models.schemas import MemoryRecord

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("/{project_id}/memory")
def list_memory(project_id: str, kind: str | None = None, db: Session = Depends(get_db)):
    records = MemoryService(db).search(project_id=project_id, kind=kind)
    return [
        {"id": m.id, "kind": m.kind, "key": m.key, "content": m.content, "created_at": m.created_at}
        for m in records
    ]


@router.post("/{project_id}/memory", status_code=201)
def save_memory(project_id: str, req: MemoryRecord, db: Session = Depends(get_db)):
    record = MemoryRecord(
        project_id=project_id,
        goal_id=req.goal_id,
        kind=req.kind,
        key=req.key,
        content=req.content,
    )
    memory = MemoryService(db).save(record)
    db.commit()
    return {"id": memory.id, "kind": memory.kind, "key": memory.key}


@router.get("/{project_id}/artifacts")
def list_artifacts(project_id: str, db: Session = Depends(get_db)):
    from app.models.entities import Goal

    artifacts = db.scalars(
        select(Artifact)
        .join(Goal, Artifact.goal_id == Goal.id)
        .where(Goal.project_id == project_id)
        .order_by(Artifact.created_at.desc())
    ).all()
    return [
        {
            "id": a.id,
            "task_id": a.task_id,
            "name": a.name,
            "artifact_type": a.artifact_type,
            "path": a.path,
            "created_at": a.created_at,
        }
        for a in artifacts
    ]


@router.get("/{project_id}/permissions")
def list_permissions(project_id: str, db: Session = Depends(get_db)):
    from app.models.entities import Permission

    perms = db.scalars(select(Permission).where(Permission.project_id == project_id)).all()
    return [{"action": p.action, "role": p.role, "allowed": p.allowed} for p in perms]


@router.post("/{project_id}/permissions", status_code=201)
def grant_permission(project_id: str, req: dict, db: Session = Depends(get_db)):
    """Grant or revoke an action for a role (spec §22). Body: {action, role, allowed}."""
    from app.models.entities import Permission

    action = req.get("action", "")
    role = req.get("role", "*")
    allowed = bool(req.get("allowed", True))
    if not action:
        raise HTTPException(400, "action is required")
    perm = db.scalars(
        select(Permission).where(
            Permission.project_id == project_id,
            Permission.action == action,
            Permission.role == role,
        )
    ).first()
    if perm:
        perm.allowed = allowed
    else:
        perm = Permission(project_id=project_id, action=action, role=role, allowed=allowed)
        db.add(perm)
    db.commit()
    return {"action": action, "role": role, "allowed": allowed}
