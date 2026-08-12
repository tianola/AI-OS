"""Permission grants + approval gating (M11)."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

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
