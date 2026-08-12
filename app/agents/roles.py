"""Specialized role agents. Each role may override tool sets or prompt behavior;
the base AgentBase already handles the gateway call + tool loop."""

from __future__ import annotations

from app.agents.base import AgentBase

# Roles are looked up by name; the base executor is sufficient for most, so the
# map mostly documents the cast. Subclasses can customize tool sets / prompts.
ROLE_AGENTS: dict[str, type[AgentBase]] = {}


def _register(name: str, cls: type[AgentBase] | None = None) -> None:
    ROLE_AGENTS[name] = cls or AgentBase


class _Coder(AgentBase):
    pass


class _Tester(AgentBase):
    pass


class _Reviewer(AgentBase):
    pass


class _Judge(AgentBase):
    pass


_register("coder", _Coder)
_register("tester", _Tester)
_register("reviewer", _Reviewer)
_register("judge", _Judge)
