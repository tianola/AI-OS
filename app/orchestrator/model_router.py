"""Role-based model selection (ROLE != MODEL, spec §23).

This layer picks which gateway model id to call for a given role/tier/policy.
Actual provider/model routing, fallbacks across providers and MCP/A2A are the
gateway's job (OmniRoute-equivalent) — we never build a second router.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from app.config.settings import settings
from app.llm.client import LLMClient, LLMClientError

logger = logging.getLogger(__name__)

# Roles our orchestrator reasons about (spec §8). Each maps to an OmniRoute
# model id (auto/* = gateway-managed smart routing across providers; the
# gateway performs actual model/provider routing + fallbacks, per Rule 2).
DEFAULT_ROLE = "analyst"

ROLE_MODEL_POLICY: dict[str, str] = {
    "director": "auto/best-reasoning",   # planning/classification: high quality
    "planner": "auto/best-chat",
    "researcher": "auto/best-chat",
    "architect": "auto/best-reasoning",
    "coder": "auto/best-coding",
    "tester": "auto/best-coding",
    "reviewer": "auto/best-reasoning",
    "analyst": "auto/best-chat",
    "judge": "auto/best-reasoning",
    "writer": "auto/best-chat",
}


@dataclass
class ModelChoice:
    model_id: str
    role: str
    tier: int


class ModelRouter:
    """Selects gateway model ids by role/tier with retry + fallback."""

    def __init__(self, client: LLMClient | None = None) -> None:
        self.client = client or LLMClient()
        self.default_model = settings.llm_model
        self.routed_model = settings.llm_routed_model

    def choose(self, role: str = DEFAULT_ROLE, tier: int = 0) -> ModelChoice:
        model_id = ROLE_MODEL_POLICY.get(role, self.default_model)
        # tier >= 3 (serious/autonomous) prefers deeper reasoning
        if tier >= 3 and role in ("analyst", "planner", "writer"):
            model_id = "auto/best-reasoning"
        return ModelChoice(model_id=model_id, role=role, tier=tier)

    def _fallback_models(self, primary: str) -> list[str]:
        # Try the role-specific model first, then general chat, then the fast tier.
        fallbacks = [primary, "auto/best-chat", "auto/best-fast"]
        return list(dict.fromkeys(fallbacks))

    def chat(
        self,
        messages: list[dict],
        role: str = DEFAULT_ROLE,
        tier: int = 0,
        max_tokens: int | None = None,
        temperature: float = 0.2,
    ):
        """Call the gateway for a role, trying the primary model then the fallback."""
        choice = self.choose(role, tier)
        last_error: Exception | None = None
        for model_id in self._fallback_models(choice.model_id):
            try:
                return self.client.chat(
                    messages,
                    model=model_id,
                    max_tokens=max_tokens,
                    temperature=temperature,
                )
            except LLMClientError as exc:
                logger.warning("model %s failed for role %s: %s", model_id, role, exc)
                last_error = exc
        raise LLMClientError(f"all gateway models failed for role {role}: {last_error}")


_router: ModelRouter | None = None


def get_router() -> ModelRouter:
    global _router
    if _router is None:
        _router = ModelRouter()
    return _router
