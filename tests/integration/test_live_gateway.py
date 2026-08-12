"""M2 acceptance: a live model call succeeds through the real gateway.

Skipped automatically when no gateway key is configured (e.g., CI without .env).
"""

from __future__ import annotations

import os

import pytest

from app.config.settings import settings

pytestmark = pytest.mark.skipif(
    not settings.llm_api_key or "localhost" in settings.llm_base_url,
    reason="live gateway key not configured",
)


def test_gateway_live_chat():
    from app.llm.client import LLMClient

    client = LLMClient()
    result = client.chat(
        [{"role": "user", "content": "Reply with exactly: GATEWAY-LIVE-OK"}],
        max_tokens=256,
        temperature=0.0,
    )
    assert "GATEWAY-LIVE-OK" in result.content
    assert result.model


def test_gateway_live_json():
    from app.llm.client import LLMClient

    client = LLMClient()
    parsed = client.chat_json(
        [{"role": "user", "content": "Return JSON exactly: {\"ok\": true}"}],
        max_tokens=256,
    )
    assert parsed.get("ok") is True


def test_router_role_selection():
    from app.orchestrator.model_router import ModelRouter

    router = ModelRouter()
    for role in ("coder", "reviewer", "analyst", "judge"):
        choice = router.choose(role)
        assert choice.model_id.startswith("auto/")
