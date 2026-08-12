"""Goal complexity classifier (spec §6): goal -> DeployRequest (tier + attributes).

Rule-first heuristic classification keeps this deterministic and cheap; the
LLM is only used to refine when the goal is ambiguous (never for routing).
"""

from __future__ import annotations

import logging

from app.models.schemas import DeployRequest

logger = logging.getLogger(__name__)

CODE_HINTS = [
    "code", "program", "script", "app", "api", "service", "function", "module",
    "class", "database", "sql", "python", "javascript", "typescript", "go",
    "rust", "java", "c++", "build", "compile", "refactor", "bug", "fix",
    "implement", "endpoint", "microservice", "sdk", "cli", "package", "test",
]
TEST_HINTS = [
    "test", "verify", "verification", "unit test", "integration test", "qa",
    "assert", "coverage", "ci", "validate",
]
RISK_HINTS = [
    "password", "secret", "key", "token", "auth", "payment", "finance",
    "bank", "credit", "health", "medical", "production", "deploy", "legal",
    "compliance", "personal data", "pii",
]
MULTI_VIEWPOINT_HINTS = [
    "compare", "trade-off", "tradeoff", "pros and cons", "evaluate", "review",
    "critique", "which is better", "alternatives", "architecture review",
]
DOMAIN_HINTS = {
    "software": ["code", "program", "software", "api", "application", "backend", "frontend"],
    "data": ["data", "database", "analytics", "pipeline", "etl", "report", "dataset"],
    "research": ["research", "survey", "paper", "analysis", "literature", "study"],
    "writing": ["write", "article", "documentation", "doc", "blog", "proposal", "email"],
    "operations": ["deploy", "infrastructure", "kubernetes", "docker", "monitor", "ops"],
}


class GoalClassifier:
    def classify(self, title: str, description: str | None = None) -> DeployRequest:
        text = f"{title} {description or ''}".lower()
        tokens = len(text.split())

        needs_code = any(h in text for h in CODE_HINTS)
        needs_verification = any(h in text for h in TEST_HINTS)
        needs_multi_viewpoint = any(h in text for h in MULTI_VIEWPOINT_HINTS)
        needs_human_approval = any(h in text for h in RISK_HINTS)
        risk_level = "high" if needs_human_approval else ("medium" if needs_code else "low")
        domain = [name for name, hints in DOMAIN_HINTS.items() if any(h in text for h in hints)]

        # Tier selection (0..4) — conservative: scale only when signals demand it.
        if tokens <= 12 and not needs_code and not needs_verification:
            tier = 0  # trivial: one model, no verification
        elif not needs_code and not needs_verification and tokens <= 40:
            tier = 1  # simple: single specialist
        elif needs_code and not needs_verification and tokens <= 60:
            tier = 2  # medium: coder + tester/verification
        elif needs_code or needs_verification or needs_multi_viewpoint:
            tier = 3  # complex: specialists + review + judge
        else:
            tier = 2
        if needs_human_approval and tier < 3:
            tier = 3
        if needs_multi_viewpoint:
            tier = max(tier, 3)

        return DeployRequest(
            complexity="trivial" if tier == 0 else "simple" if tier == 1 else "medium" if tier == 2 else "complex" if tier == 3 else "large",
            domain=domain,
            tools_required=(["dev"] if needs_code else []) + (["verification"] if needs_verification else []),
            risk_level=risk_level,
            estimated_tokens=max(200, tokens * 150),
            needs_verification=needs_verification or needs_code,
            needs_multi_viewpoint=needs_multi_viewpoint,
            needs_code_execution=needs_code,
            needs_human_approval=needs_human_approval,
            tier=tier,
        )
