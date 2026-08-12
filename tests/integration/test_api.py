"""API integration tests: goals/tasks/schedules/approvals via TestClient."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


def test_goal_crud_flow(client):
    r = client.post("/goals", json={"title": "Explain Redis caching benefits", "description": "Short"})
    assert r.status_code == 201
    goal = r.json()
    assert goal["status"] == "created"

    r = client.get(f"/goals/{goal['id']}")
    assert r.status_code == 200
    assert r.json()["title"] == "Explain Redis caching benefits"

    r = client.post(f"/goals/{goal['id']}/plan")
    assert r.status_code == 200
    tasks = r.json()
    assert len(tasks) >= 1

    r = client.get("/tasks", params={"goal_id": goal["id"]})
    assert r.status_code == 200
    assert len(r.json()) == len(tasks)

    r = client.get(f"/tasks/{tasks[0]['id']}")
    assert r.status_code == 200
    assert r.json()["goal_id"] == goal["id"]


def test_metrics(client):
    r = client.get("/metrics")
    assert r.status_code == 200
    body = r.json()
    assert body["goals_total"] >= 1
    assert "tasks_total" in body


def test_schedule_crud(client):
    r = client.post("/scheduler/jobs", json={"name": "daily", "cron": "0 6 * * *", "goal_template": {"title": "Daily digest"}})
    assert r.status_code == 201
    sched = r.json()
    assert sched["enabled"] is True

    r = client.get("/scheduler/jobs")
    assert r.status_code == 200
    assert any(s["id"] == sched["id"] for s in r.json())

    r = client.delete(f"/scheduler/jobs/{sched['id']}")
    assert r.status_code == 204


def test_approval_flow(client):
    r = client.post("/approvals", json={"action": "deploy", "reason": "ship v1"})
    assert r.status_code == 201
    approval = r.json()
    assert approval["status"] == "pending"

    r = client.post(f"/approvals/{approval['id']}/approve")
    assert r.status_code == 200
    assert r.json()["status"] == "approved"

    r = client.post(f"/approvals/{approval['id']}/reject")
    assert r.status_code == 409  # already decided
