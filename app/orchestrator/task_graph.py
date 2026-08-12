"""Task graph builder (spec §4, §5).

Turns a classified goal into a dependency-ordered list of tasks with assigned
roles. Tier scales the team: 0 = one task / one model, 4 = full team with
review + judge. ROLE != MODEL: roles are assigned here; model selection is the
gateway's job (model_router).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from app.models.schemas import DeployRequest

STATUS_PENDING = "pending"


def _new_id() -> str:
    return str(uuid.uuid4())


@dataclass
class TaskSpec:
    title: str
    role: str
    description: str = ""
    depends_on: list[str] = field(default_factory=list)
    priority: int = 0
    input_artifacts: dict = field(default_factory=dict)
    id: str = field(default_factory=_new_id)


class TaskGraphBuilder:
    def build(self, goal_id: str, title: str, req: DeployRequest) -> dict:
        """Return {'tier':.., 'tasks': [TaskSpec...]} with dependency ordering."""
        tier = req.tier
        tasks: list[TaskSpec] = []

        analysis = TaskSpec(
            title=f"Analyze goal: {title}",
            role="analyst" if tier < 3 else "architect",
            description="Clarify requirements, constraints and acceptance criteria.",
        )
        tasks.append(analysis)

        if tier >= 4:
            research = TaskSpec(
                title="Research background and constraints",
                role="researcher",
                depends_on=[analysis.id],
                description="Gather context, prior art and data needed for the solution.",
            )
            tasks.append(research)
            analysis.depends_on.append(research.id)  # architect may refine after research
            analysis.role = "architect"

        if req.needs_code_execution or tier >= 3:
            coder = TaskSpec(
                title="Implement the solution",
                role="coder",
                depends_on=[analysis.id],
                description="Produce code/files implementing the agreed plan.",
                input_artifacts={"acceptance": "acceptance criteria from analysis"},
                priority=1,
            )
            tasks.append(coder)
            verifier = TaskSpec(
                title="Verify the implementation",
                role="tester",
                depends_on=[coder.id],
                description="Run tests / checks; report results.",
                priority=2,
            )
            tasks.append(verifier)
            if tier >= 3:
                reviewer = TaskSpec(
                    title="Review the implementation",
                    role="reviewer",
                    depends_on=[verifier.id],
                    description="Review code quality, correctness and test coverage.",
                    priority=3,
                )
                tasks.append(reviewer)
        else:
            deliver = TaskSpec(
                title="Produce the deliverable",
                role="analyst" if tier <= 1 else "writer",
                depends_on=[analysis.id],
                description="Produce the final answer/artifact for the goal.",
                priority=1,
            )
            tasks.append(deliver)

        plan = {
            "tier": tier,
            "complexity": req.complexity,
            "roles": sorted({t.role for t in tasks}),
            "needs_verification": req.needs_verification,
            "needs_human_approval": req.needs_human_approval,
        }
        return {"tier": tier, "plan": plan, "tasks": tasks}
