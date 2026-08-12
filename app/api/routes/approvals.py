"""Approval endpoints (spec §21, M11)."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.db import get_db
from app.models.entities import Approval
from app.models.schemas import ApprovalOut, ApprovalRequest

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.post("", response_model=ApprovalOut, status_code=201)
def request_approval(req: ApprovalRequest, db: Session = Depends(get_db)) -> ApprovalOut:
    approval = Approval(
        project_id=req.project_id,
        goal_id=req.goal_id,
        action=req.action,
        reason=req.reason,
        status="pending",
    )
    db.add(approval)
    db.commit()
    db.refresh(approval)
    return ApprovalOut.model_validate(approval)


@router.get("", response_model=list[ApprovalOut])
def list_approvals(status: str | None = None, db: Session = Depends(get_db)) -> list[ApprovalOut]:
    q = select(Approval).order_by(Approval.created_at.desc())
    if status:
        q = q.where(Approval.status == status)
    return [ApprovalOut.model_validate(a) for a in db.scalars(q)]


@router.post("/{approval_id}/approve", response_model=ApprovalOut)
def approve(approval_id: str, actor: str = "human", db: Session = Depends(get_db)) -> ApprovalOut:
    approval = db.get(Approval, approval_id)
    if approval is None:
        raise HTTPException(status_code=404, detail="approval not found")
    if approval.status != "pending":
        raise HTTPException(status_code=409, detail="approval already decided")
    approval.status = "approved"
    approval.decided_by = actor
    approval.decided_at = datetime.now(timezone.utc)
    db.commit()
    from app.security.audit import log_audit

    log_audit("approval", approval_id, "approval.approved", actor=actor)
    db.refresh(approval)
    return ApprovalOut.model_validate(approval)


@router.post("/{approval_id}/reject", response_model=ApprovalOut)
def reject(approval_id: str, actor: str = "human", db: Session = Depends(get_db)) -> ApprovalOut:
    approval = db.get(Approval, approval_id)
    if approval is None:
        raise HTTPException(status_code=404, detail="approval not found")
    if approval.status != "pending":
        raise HTTPException(status_code=409, detail="approval already decided")
    approval.status = "rejected"
    approval.decided_by = actor
    approval.decided_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(approval)
    return ApprovalOut.model_validate(approval)
