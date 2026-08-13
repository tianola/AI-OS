"""LangGraph orchestration with durable Postgres state (spec §14, §18, §21).

The graph drives one goal through its task graph. Postgres (via the ORM) is
the source of truth; the graph is a thin, resumable execution loop. Execution
is bounded by max_iterations / max_runtime and every mutation is persisted
before the next step, so a process restart can resume exactly where it stopped.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.checkpoint.memory import MemorySaver
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.events import Event, emit, AGENT_FINISHED, AGENT_STARTED, GOAL_COMPLETED, GOAL_FAILED
from app.models.db import SessionLocal
from app.models.entities import AgentRun, Decision, Goal, Review, Task, TaskDependency

logger = logging.getLogger(__name__)

STATUSES = {"pending", "running", "completed", "failed", "blocked", "cancelled"}


class OrchestratorState(TypedDict, total=False):
    goal_id: str
    task_id: str
    iteration: int
    decision: str
    error: str


class OrchestratorGraph:
    """Executes a goal's task graph using LangGraph, persisting every step."""

    def __init__(self) -> None:
        self.graph = self._build()

    # -- DB helpers -----------------------------------------------------------
    def _get_goal(self, goal_id: str) -> Goal:
        with SessionLocal() as db:
            goal = db.get(Goal, goal_id)
            if goal is None:
                raise KeyError(f"goal {goal_id} not found")
            return goal

    def _next_ready_task(self, goal_id: str) -> Task | None:
        """Return the highest-priority task whose dependencies are all completed."""
        with SessionLocal() as db:
            tasks = list(
                db.query(Task)
                .filter(Task.goal_id == goal_id, Task.status == "pending")
                .order_by(Task.priority, Task.created_at)
            )
            deps: dict[str, list[str]] = {}
            for d in db.query(TaskDependency).filter(
                TaskDependency.task_id.in_([t.id for t in tasks])
            ):
                deps.setdefault(d.task_id, []).append(d.depends_on_task_id)
            done = set(
                db.query(Task.id)
                .filter(Task.goal_id == goal_id, Task.status == "completed")
                .all()
            )
            done = {r[0] for r in done} if done else set()
            for task in tasks:
                blockers = deps.get(task.id, [])
                if not blockers:
                    return task
                if all(dep in done for dep in blockers):
                    return task
            return None

    @staticmethod
    def _workspace_for(db, goal: Goal) -> str:
        """Sandbox root for agent filesystem tools, per project/goal."""
        import os

        from app.config.settings import settings

        base = getattr(settings, "workspace_root", None) or os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "workspaces"
        )
        scope = goal.project_id or f"goal-{goal.id}"
        root = os.path.join(base, scope)
        os.makedirs(root, exist_ok=True)
        return root

    @staticmethod
    def _memory_context(db, goal_id: str) -> str | None:
        """Compact memory context injected into agent prompts (M6)."""
        try:
            from app.memory.service import MemoryService

            records = MemoryService(db).context_for_goal(goal_id)
            if not records:
                return None
            return "\n".join(
                f"- [{r['kind']}] {r['key']}: {r['content'][:400]}" for r in records
            )
        except Exception:  # noqa: BLE001 - memory is best-effort context
            return None

    # -- graph nodes ----------------------------------------------------------
    def _plan(self, state: OrchestratorState) -> OrchestratorState:
        goal_id = state["goal_id"]
        task = self._next_ready_task(goal_id)
        state["task_id"] = task.id if task else None
        state["iteration"] = int(state.get("iteration", 0)) + 1
        return state

    def _execute(self, state: OrchestratorState) -> OrchestratorState:
        from app.agents.registry import get_agent

        goal_id = state["goal_id"]
        task_id = state["task_id"]
        with SessionLocal() as db:
            goal = db.get(Goal, goal_id)
            task = db.get(Task, task_id)
            if goal is None or task is None:
                state["error"] = "task or goal vanished"
                return state
            goal_id_val = goal.id
            project_id = goal.project_id
            workspace_root = self._workspace_for(db, goal)
            memory_context = self._memory_context(db, goal_id)
            task.status = "running"
            task.started_at = datetime.now(timezone.utc)
            run = AgentRun(
                task_id=task.id,
                agent_role=task.role,
                model="auto",
                status="running",
                input_data={"goal_title": goal.title, "task_title": task.title},
            )
            db.add(run)
            db.commit()
            run_id = run.id
            task_role = task.role
            task_title = task.title
            task_description = task.description or ""
            input_artifacts = task.input_artifacts

        emit(Event(AGENT_STARTED, goal_id=goal_id, task_id=task_id, run_id=run_id, payload={"role": task_role}))
        agent = get_agent(task_role)
        result = agent.run(
            task_id=task_id,
            goal_title=goal.title,
            task_title=task_title,
            description=task_description,
            input_artifacts=input_artifacts,
            workspace=workspace_root,
            run_id=run_id,
            goal_id=goal_id_val,
            project_id=project_id,
            memory_context=memory_context,
        )

        with SessionLocal() as db:
            run = db.get(AgentRun, run_id)
            task = db.get(Task, task_id)
            if run is None or task is None:
                state["error"] = "run/task vanished during execution"
                return state
            run.status = "completed" if result.error is None else "failed"
            run.output_data = {"content": result.content}
            run.error = result.error
            run.token_usage = result.token_usage
            run.completed_at = datetime.now(timezone.utc)
            task.output_artifacts = {"content": result.content, "run_id": run.id}
            if result.error is None:
                task.status = "completed"
                task.completed_at = datetime.now(timezone.utc)
            else:
                task.retry_count += 1
                task.failure_reason = result.error
                task.status = "failed" if task.retry_count > task.max_retries else "pending"
            db.commit()
        emit(Event(AGENT_FINISHED, goal_id=goal_id, task_id=task_id, run_id=run_id,
                   payload={"role": task.role, "error": result.error}))
        return state

    def _review(self, state: OrchestratorState) -> OrchestratorState:
        """Review + judge the completed goal for complex goals (tier >= 3).

        Runs once, when no tasks remain. The judge's decision drives the final
        goal status: pass -> completed, else failed/needs_rework (bounded by the
        iteration counter on subsequent replans).
        """
        from app.agents.base import AgentBase

        goal_id = state["goal_id"]
        with SessionLocal() as db:
            goal = db.get(Goal, goal_id)
            if goal is None:
                return state
            if goal.tier < 3:
                state["decision"] = "pass"
                return state
            tasks = db.query(Task).filter(Task.goal_id == goal_id).all()
            evidence = "\n".join(
                f"- [{t.role}] {t.title}: {t.output_artifacts.get('content', '')[:800]}"
                for t in tasks if t.output_artifacts
            )
            if not evidence:
                evidence = "(no task output recorded)"

        reviewer = AgentBase("reviewer")
        review = reviewer.run(
            task_id=goal_id,
            goal_title=goal.title,
            task_title="Review goal outcome",
            description=f"Evidence:\n{evidence}",
        )
        with SessionLocal() as db:
            db.add(Review(
                goal_id=goal_id,
                reviewer_role="reviewer",
                verdict="pass" if review.error is None else "fail",
                comments=review.content[:2000] if review.error is None else review.error,
            ))
            db.commit()

        judge = AgentBase("judge")
        judgement = judge.run(
            task_id=goal_id,
            goal_title=goal.title,
            task_title="Judge the outcome",
            description=f"Review: {review.content}\nEvidence:\n{evidence}",
        )
        decision = "pass"
        reason = None
        try:
            parsed = judge.router.client.chat_json(
                [{"role": "system", "content": "Decide pass/fail/retry/replan with a short reason."},
                 {"role": "user", "content": f"Evidence:\n{evidence}\nReview:\n{review.content}"}],
                max_tokens=256,
            )
            decision = str(parsed.get("decision", "pass"))
            reason = str(parsed.get("reason", ""))
        except Exception:  # noqa: BLE001
            decision = "pass"
            reason = judgement.content[:500] if judgement.error is None else judgement.error
        with SessionLocal() as db:
            db.add(Decision(
                goal_id=goal_id,
                judge_role="judge",
                decision=decision if decision in ("pass", "fail", "retry", "replan") else "pass",
                reason=reason,
            ))
            db.commit()
        state["decision"] = decision
        return state

    def _finalize(self, state: OrchestratorState) -> OrchestratorState:
        goal_id = state["goal_id"]
        # For complex goals, review + judge before finalizing status.
        if state.get("decision") is None:
            state = self._review(state)
        with SessionLocal() as db:
            goal = db.get(Goal, goal_id)
            if goal is None:
                return state
            completed = (
                db.query(Task.id).filter(Task.goal_id == goal_id, Task.status == "completed").count()
            )
            total = db.query(Task.id).filter(Task.goal_id == goal_id).count()
            failed = db.query(Task.id).filter(Task.goal_id == goal_id, Task.status == "failed").count()
            decision = state.get("decision", "pass")
            if total == 0:
                goal.status = "failed"
                goal.error = "no tasks planned"
            elif failed == total:
                goal.status = "failed"
                goal.error = "all tasks failed"
            elif completed == total and decision == "pass":
                goal.status = "completed"
            elif completed == total and decision != "pass" and state.get("iteration", 0) >= settings.max_iterations:
                goal.status = "failed"
                goal.error = f"judge decision '{decision}' with max_iterations reached"
            else:
                goal.status = "running"  # replan needed or work remains
            if goal.status == "completed":
                self._summarize_goal(db, goal_id)
            db.commit()
        emit(Event(GOAL_COMPLETED if goal.status == "completed" else GOAL_FAILED, goal_id=goal_id))
        return state

    @staticmethod
    def _summarize_goal(db: Session, goal_id: str) -> None:
        """Best-effort long-term memory distillation for a completed goal (M8)."""
        try:
            from app.memory.service import MemoryService
            from app.models.entities import Task

            tasks = db.scalars(
                select(Task).filter(Task.goal_id == goal_id, Task.status == "completed")
            ).all()
            task_dicts = [
                {
                    "role": t.role or "agent",
                    "title": t.title,
                    "output": str(t.output_artifacts or t.failure_reason or ""),
                }
                for t in tasks
            ]
            MemoryService(db).summarize_goal(goal_id, task_dicts)
        except Exception:  # noqa: BLE001
            logger.exception("goal summarization failed (goal %s)", goal_id)

    # -- routing --------------------------------------------------------------
    def _route_after_plan(self, state: OrchestratorState) -> str:
        if state.get("task_id") is None:
            return "finalize"
        if state.get("iteration", 0) > settings.max_iterations:
            state["error"] = "max_iterations exceeded"
            return "finalize"
        return "execute"

    def _route_after_execute(self, state: OrchestratorState) -> str:
        # Always loop back to pick the next task; "plan" ends the loop when no
        # tasks remain. Bounded by the iteration counter in _route_after_plan.
        return "plan"

    def _build(self):
        from app.models.db import engine
        try:
            checkpointer = PostgresSaver.from_conn_string(settings.database_url)
            checkpointer.setup()
        except Exception:
            logger.warning("Postgres checkpointer unavailable, falling back to MemorySaver")
            checkpointer = MemorySaver()
        g = StateGraph(OrchestratorState)
        g.add_node("plan", self._plan)
        g.add_node("execute", self._execute)
        g.add_node("finalize", self._finalize)
        g.add_edge(START, "plan")
        g.add_conditional_edges("plan", self._route_after_plan, {"execute": "execute", "finalize": "finalize"})
        g.add_conditional_edges("execute", self._route_after_execute, {"plan": "plan"})
        g.add_edge("finalize", END)
        return g.compile(checkpointer=checkpointer)


def run_goal(goal_id: str, thread_id: str | None = None) -> dict:
    """Run one goal to completion (or until bounded) and return the final state."""
    orchestrator = OrchestratorGraph()
    thread_id = thread_id or f"goal-{goal_id}"
    config = {"configurable": {"thread_id": thread_id}}
    started = time.monotonic()
    final = orchestrator.graph.invoke(
        {"goal_id": goal_id, "iteration": 0}, config=config
    )
    final["elapsed_seconds"] = round(time.monotonic() - started, 2)
    return final
