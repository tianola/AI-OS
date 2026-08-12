"""Permission grants + approval gating (M11)."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api.main import app
from app.approvals.service import request_approval
from app.models.db import SessionLocal
from app.models.entities import Permission, Project


def _mk_project() -> str:
    pid = f"proj-sec-{uuid.uuid4().hex[:10]}"
    with SessionLocal() as db:
        db.add(Project(id=pid, name="Security Test"))
        db.commit()
    return pid


def test_grant_permission_via_api_and_gate(monkeypatch):
    monkeypatch.setattr("app.config.settings.settings.autonomy_enabled", True)
    pid = _mk_project()
    with TestClient(app) as client:
        r = client.post(
            f"/projects/{pid}/permissions",
            json={"action": "tool.run_shell", "role": "coder", "allowed": True},
        )
        assert r.status_code == 201
        r = client.get(f"/projects/{pid}/permissions")
        assert any(p["action"] == "tool.run_shell" and p["allowed"] for p in r.json())

    allowed, msg = request_approval(pid, None, action="tool.run_shell", reason="test")
    assert allowed, msg


def test_revoke_permission_gates_again(monkeypatch):
    monkeypatch.setattr("app.config.settings.settings.autonomy_enabled", True)
    pid = _mk_project()
    with SessionLocal() as db:
        db.add(Permission(project_id=pid, action="tool.run_shell", role="*", allowed=False))
        db.commit()
    allowed, msg = request_approval(pid, None, action="tool.run_shell", reason="test")
    assert not allowed
    assert "APPROVAL_REQUIRED" in msg


def test_api_key_auth_gates_endpoints():
    """M10-11: optional bearer token protects the API surface."""
    from app.api.main import create_app
    from app.config.settings import settings
    from app.models.entities import AuditLog

    original = settings.api_key
    settings.api_key = "s3cret-token"
    try:
        from fastapi.testclient import TestClient

        app = create_app()
        with TestClient(app) as client:
            # health stays open
            assert client.get("/health").status_code == 200
            # protected endpoints reject without a key
            assert client.get("/goals").status_code == 401
            # valid key passes
            assert client.get("/goals", headers={"X-API-Key": "s3cret-token"}).status_code == 200
            assert (
                client.get("/goals", headers={"Authorization": "Bearer s3cret-token"}).status_code == 200
            )
    finally:
        settings.api_key = original


def test_audit_log_written_on_goal_create():
    from app.models.schemas import GoalCreate
    from app.models.entities import AuditLog, Goal
    from app.director.director import Director

    with SessionLocal() as db:
        goal = Director(db).create_goal(GoalCreate(title="audited", description="x"))
    with SessionLocal() as db:
        rows = db.scalars(
            select(AuditLog).where(AuditLog.entity_type == "goal", AuditLog.entity_id == goal.id)
        ).all()
        assert any(r.action == "goal.created" for r in rows)
