"""Agent registry (spec §13): role -> factory. The orchestrator looks agents up
here instead of hard-coding classes."""

from __future__ import annotations

from app.agents.base import AgentBase
from app.agents.roles import ROLE_AGENTS

_REGISTRY: dict[str, type[AgentBase]] = {}


def register(role: str, cls: type[AgentBase]) -> None:
    _REGISTRY[role] = cls


def get_agent(role: str) -> AgentBase:
    cls = _REGISTRY.get(role) or ROLE_AGENTS.get(role, AgentBase)
    return cls(role)


def available_roles() -> list[str]:
    return sorted(set(_REGISTRY) | set(ROLE_AGENTS) | {"executor"})
