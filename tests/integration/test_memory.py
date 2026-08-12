"""Memory subsystem (M6): persistence, search, context injection, API."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api.main import app
from app.director.director import Director
from app.memory.service import MemoryService
from app.models.db import SessionLocal
from app.models.entities import Goal, Memory
from app.models.schemas import GoalCreate, MemoryRecord


def test_memory_service_save_search_context():
    with SessionLocal() as db:
        goal = Director(db).create_goal(GoalCreate(title="Memory test", description="x"))
        goal_id = goal.id
        svc = MemoryService(db)
        svc.save(MemoryRecord(kind="short", key="pref", content={"lang": "python"}, goal_id=goal_id))
        db.commit()

    with SessionLocal() as db:
        svc = MemoryService(db)
        found = svc.search(goal_id=goal_id)
        assert len(found) == 1
        assert found[0].content["lang"] == "python"
        context = svc.context_for_goal(goal_id)
        assert any(c["key"] == "pref" and c["kind"] == "short" for c in context)


def test_summarize_goal_persists_long_memory(monkeypatch):
    """M8: completed work is distilled into a durable 'long' memory record."""
    from tests.conftest import _FakeChatResult

    with SessionLocal() as db:
        goal = Goal(title="summarize-me", status="completed")
        db.add(goal)
        db.commit()
        goal_id = goal.id

    class _FakeRouter:
        def chat(self, *args, **kwargs):
            return _FakeChatResult(content="KEY DECISION: the answer is 42.")

    monkeypatch.setattr("app.orchestrator.model_router.get_router", lambda: _FakeRouter())

    with SessionLocal() as db:
        service = MemoryService(db)
        summary = service.summarize_goal(
            goal_id,
            [{"role": "coder", "title": "Compute", "output": "computed 42"}],
        )
        assert summary is not None
        assert summary["summary"] == "KEY DECISION: the answer is 42."

    with SessionLocal() as db:
        long_mem = db.scalars(
            select(Memory).where(Memory.goal_id == goal_id, Memory.kind == "long")
        ).all()
        assert len(long_mem) == 1
        assert long_mem[0].content["summary"] == "KEY DECISION: the answer is 42."


def test_summarize_goal_handles_empty_tasks():
    with SessionLocal() as db:
        assert MemoryService(db).summarize_goal("g-none", []) is None


def test_memory_api_roundtrip():
    import uuid

    from app.models.db import SessionLocal
    from app.models.entities import Project

    project_id = f"proj-mem-{uuid.uuid4().hex[:10]}"
    with SessionLocal() as db:
        proj = Project(id=project_id, name="Memory Project")
        db.add(proj)
        db.commit()

    with TestClient(app) as client:
        r = client.post(
            f"/projects/{project_id}/memory",
            json={"kind": "project", "key": "db-url", "content": {"url": "postgres://x"}},
        )
        assert r.status_code == 201
        memory_id = r.json()["id"]
        r = client.get(f"/projects/{project_id}/memory")
        assert r.status_code == 200
        assert any(m["id"] == memory_id for m in r.json())

        r = client.get(f"/projects/{project_id}/memory", params={"kind": "project"})
        assert any(m["key"] == "db-url" for m in r.json())
