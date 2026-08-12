"""Live end-to-end acceptance: goal through the real gateway -> completed + long memory."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.director.director import Director
from app.models.db import SessionLocal
from app.models.entities import Goal, Memory
from app.models.schemas import GoalCreate
from app.orchestrator.graph import run_goal


def main() -> None:
    db = SessionLocal()
    director = Director(db)
    goal = director.create_goal(
        GoalCreate(
            title="Write a one-line Python function returning 42",
            description="Minimal task so the live gateway run stays small.",
        )
    )
    print("GOAL:", goal.id, goal.status)
    director.run_goal(goal.id)
    final = run_goal(goal.id)
    print("DECISION:", final.get("decision"))
    with SessionLocal() as s:
        g = s.get(Goal, goal.id)
        mem = s.query(Memory).filter_by(goal_id=goal.id, kind="long").all()
        print("GOAL_STATUS:", g.status)
        print("LONG_MEMORY:", len(mem), mem[0].content["summary"][:120] if mem else None)
    ok = g.status == "completed" and len(mem) >= 1
    print("LIVE_E2E:", "PASS" if ok else "FAIL")


if __name__ == "__main__":
    main()
