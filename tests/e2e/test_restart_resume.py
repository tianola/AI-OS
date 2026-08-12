"""M4 acceptance: a goal survives a process restart (Postgres is source of truth).

We simulate a restart by closing the session/engine and opening a fresh one
(equivalent to a new process reading the same PostgreSQL state), and by running
the orchestration in two separate graph instances.
"""

from __future__ import annotations

from app.director.director import Director
from app.models.db import SessionLocal, engine
from app.models.entities import Goal, Task
from app.models.schemas import GoalCreate
from app.orchestrator.graph import OrchestratorGraph


def test_goal_state_survives_session_restart(fake_router):
    goal_id = None
    # "process" #1: create + plan + run partially
    with SessionLocal() as db:
        director = Director(db)
        goal = director.create_goal(GoalCreate(title="Build a Python tool", description="With tests"))
        director.run_goal(goal.id)
        goal_id = goal.id
    engine.dispose()  # force a fresh connection pool, simulating a restart

    # "process" #2: read the same goal from Postgres
    with SessionLocal() as db:
        g = db.get(Goal, goal_id)
        assert g is not None, "goal survived restart"
        assert g.status == "running"
        assert g.tier >= 2
        tasks = db.query(Task).filter(Task.goal_id == goal_id).all()
        assert len(tasks) >= 2, "planned tasks survived restart"

    # "process" #2 continues the run on a fresh graph instance
    orchestrator = OrchestratorGraph()
    final = orchestrator.graph.invoke(
        {"goal_id": goal_id, "iteration": 0},
        config={"configurable": {"thread_id": f"resume-{goal_id}"}},
    )
    assert final.get("decision") == "pass"

    with SessionLocal() as db:
        g = db.get(Goal, goal_id)
        assert g.status == "completed"


def test_goal_completed_after_full_run_in_single_process(fake_router):
    with SessionLocal() as db:
        director = Director(db)
        goal = director.create_goal(GoalCreate(title="Summarize a report", description="One page"))
        director.run_goal(goal.id)
        goal_id = goal.id
    orchestrator = OrchestratorGraph()
    orchestrator.graph.invoke(
        {"goal_id": goal_id, "iteration": 0},
        config={"configurable": {"thread_id": f"t-{goal_id}"}},
    )
    with SessionLocal() as db:
        assert db.get(Goal, goal_id).status == "completed"
