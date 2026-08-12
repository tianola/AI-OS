"""Shared fixtures: deterministic stub gateway for orchestration tests.

The full orchestration path (Director -> graph -> agents -> DB) is exercised
against a stub router so tests are fast and hermetic. Live-gateway behavior is
covered by separate integration tests (tests/integration/test_live_gateway.py,
skipped when no gateway key is available).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

import pytest


@dataclass
class _FakeChatResult:
    content: str
    model: str = "test-model"
    usage: dict = field(default_factory=lambda: {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30})
    finish_reason: str = "stop"
    raw: dict = field(default_factory=dict)


class _FakeClient:
    """Minimal fake of LLMClient for chat_json."""

    def __init__(self, content: str = "") -> None:
        self._content = content

    def chat_json(self, *args, **kwargs) -> dict:
        try:
            return json.loads(self._content)
        except json.JSONDecodeError:
            return {"decision": "pass", "reason": self._content}


class FakeRouter:
    """Deterministic router: returns role-specific canned content."""

    def __init__(self) -> None:
        self.calls: list[dict] = []
        self.client = _FakeClient(json.dumps({"decision": "pass", "reason": "stub"}))

    def choose(self, role: str = "analyst", tier: int = 0):
        from app.orchestrator.model_router import ModelChoice

        return ModelChoice(model_id="test-model", role=role, tier=tier)

    def chat(self, messages, role="analyst", tier=0, max_tokens=None, temperature=0.2):
        self.calls.append({"role": role, "messages": messages})
        content = f"RESULT[{role}]"
        if role == "judge":
            content = json.dumps({"decision": "pass", "reason": "tests pass"})
        return _FakeChatResult(content=content)


@pytest.fixture
def fake_router(monkeypatch):
    router = FakeRouter()
    monkeypatch.setattr("app.agents.base.get_router", lambda: router)
    # Memory summarization (M8) resolves the router inside the memory service.
    monkeypatch.setattr("app.orchestrator.model_router.get_router", lambda: router)
    return router
