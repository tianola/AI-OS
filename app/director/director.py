"""Director (spec §5): receive goal -> classify -> plan -> persist -> dispatch.

The Director reasons in terms of roles and task requirements only. Model and
provider routing belong to the gateway (model_router / OmniRoute), per Rule 2.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.events import Event, emit, GOAL_CLASSIFIED, GOAL_CREATED, GOAL_PLANNED
from app.models.entities import Goal, Project, Task, TaskDependency
from app.models.schemas import GoalCreate, GoalOut
from app.orchestrator.classifier import GoalClassifier
from app.orchestrator.task_graph import TaskGraphBuilder

logger = logging.getLogger(__name__)


class DirectorError(Exception):
    pass


class Director:
    def __init__(
        self,
        db: Session,
        classifier: GoalClassifier | None = None,
        graph_builder: TaskGraphBuilder | None = None,
    ) -> None:
        self.db = db
        self.classifier = classifier or GoalClassifier()
        self.graph_builder = graph_builder or TaskGraphBuilder()

    # -- persistence helpers -------------------------------------------------
    def _ensure_project(self, project_id: str | None) -> str | None:
        if not project_id:
            return None
        project = self.db.get(Project, project_id)
        if not project:
            raise DirectorError(f"project {project_id} not found")
        return project.id

    # -- public API ----------------------------------------------------------
    def create_goal(self, req: GoalCreate) -> GoalOut:
        project_id = self._ensure_project(req.project_id)
        goal = Goal(
            project_id=project_id,
            title=req.title,
            description=req.description,
            status="created",
        )
        self.db.add(goal)
        self.db.flush()
        emit(Event(GOAL_CREATED, goal_id=goal.id, payload={"title": goal.title}))
        from app.security.audit import log_audit

        log_audit("goal", goal.id, "goal.created", details={"title": goal.title})
        self.db.commit()
        self.db.refresh(goal)
        return GoalOut.model_validate(goal)

    def classify_goal(self, goal: Goal) -> dict:
        req = self.classifier.classify(goal.title, goal.description)
        goal.complexity = req.model_dump()
        goal.tier = req.tier
        self.db.flush()
        emit(Event(GOAL_CLASSIFIED, goal_id=goal.id, payload={"tier": req.tier, "complexity": req.complexity}))
        return req.model_dump()

    def plan_goal(self, goal: Goal) -> list[Task]:
        req = self.classifier.classify(goal.title, goal.description)
        graph = self.graph_builder.build(goal.id, goal.title, req)
        plan = graph["plan"]
        goal.plan = plan
        goal.tier = req.tier

        tasks: list[Task] = []
        for spec in graph["tasks"]:
            task = Task(
                id=spec.id,
                goal_id=goal.id,
                title=spec.title,
                description=spec.description,
                role=spec.role,
                status="pending",
                priority=spec.priority,
                input_artifacts=spec.input_artifacts,
            )
            self.db.add(task)
            tasks.append(task)
        self.db.flush()
        for spec in graph["tasks"]:
            for dep_id in spec.depends_on:
                dep = self.db.get(Task, dep_id)
                if dep is not None:
                    self.db.add(TaskDependency(task_id=spec.id, depends_on_task_id=dep_id))
        self.db.flush()
        emit(Event(GOAL_PLANNED, goal_id=goal.id, payload={"task_count": len(tasks), "tier": req.tier}))
        return tasks

    def run_goal(self, goal_id: str, max_iterations: int | None = None) -> GoalOut:
        """Classify + plan + mark started. Execution is driven by the orchestrator."""
        goal = self.db.get(Goal, goal_id)
        if not goal:
            raise DirectorError(f"goal {goal_id} not found")
        self.classify_goal(goal)
        self.plan_goal(goal)
        goal.status = "running"
        goal.error = None
        self.db.commit()
        self.db.refresh(goal)
        return GoalOut.model_validate(goal)

    def get_goal(self, goal_id: str) -> GoalOut | None:
        goal = self.db.get(Goal, goal_id)
        if not goal:
            return None
        return GoalOut.model_validate(goal)

    def get_goal_tasks(self, goal_id: str) -> list[Task]:
        return list(self.db.scalars(select(Task).where(Task.goal_id == goal_id).order_by(Task.priority, Task.created_at)))
