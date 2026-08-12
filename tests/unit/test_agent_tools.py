"""Agent tool loop: TOOL_CALL protocol, persistence, approval gating."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.agents.base import AgentBase
from app.models.db import SessionLocal
from app.models.entities import Approval, ToolCall


@dataclass
class FakeResult:
    content: str
    usage: dict = field(default_factory=dict)


class ToolSequenceRouter:
    """Returns a TOOL_CALL on first call, then a final answer."""

    def __init__(self, call_line: str, final: str = "DONE") -> None:
        self.calls = 0
        self.call_line = call_line
        self.final = final

    def chat(self, messages, role="analyst", tier=0, max_tokens=None, temperature=0.2):
        self.calls += 1
        content = self.call_line if self.calls == 1 else self.final
        return FakeResult(content)


def test_agent_uses_tool_and_persists_call(monkeypatch, tmp_path):
    workspace = str(tmp_path)
    (tmp_path / "in.txt").write_text("payload")
    router = ToolSequenceRouter(
        'TOOL_CALL: {"name": "read_file", "args": {"path": "in.txt"}}'
    )
    monkeypatch.setattr("app.agents.base.get_router", lambda: router)

    agent = AgentBase("coder")
    result = agent.run(
        task_id="task-1",
        goal_title="Goal",
        task_title="Read the file",
        workspace=workspace,
        run_id=None,
    )
    assert result.error is None
    assert result.content == "DONE"
    assert router.calls == 2  # tool call + final answer

    with SessionLocal() as db:
        calls = db.query(ToolCall).all()
        assert len(calls) >= 1
        assert calls[-1].tool_name == "read_file"
        assert calls[-1].result.get("ok") is True


def test_sensitive_tool_creates_approval(monkeypatch, tmp_path):
    monkeypatch.setattr("app.config.settings.settings.autonomy_enabled", True)
    router = ToolSequenceRouter(
        'TOOL_CALL: {"name": "run_shell", "args": {"command": "echo hi"}}'
    )
    monkeypatch.setattr("app.agents.base.get_router", lambda: router)
    agent = AgentBase("coder")
    result = agent.run(
        task_id="task-2",
        goal_title="G",
        task_title="Run shell",
        workspace=str(tmp_path),
    )
    assert result.error is None
    with SessionLocal() as db:
        # the sensitive call was blocked and recorded as a pending approval
        assert db.query(Approval).filter_by(action="tool.run_shell", status="pending").count() >= 1
        failed_calls = db.query(ToolCall).filter_by(tool_name="run_shell", status="failed").all()
        assert failed_calls and "APPROVAL_REQUIRED" in failed_calls[-1].result.get("summary", "")


def test_malformed_tool_call_is_ignored(monkeypatch, tmp_path):
    router = ToolSequenceRouter('TOOL_CALL: {"name": "read_file", "args": {"path":')
    monkeypatch.setattr("app.agents.base.get_router", lambda: router)
    agent = AgentBase("analyst")
    result = agent.run(task_id="task-3", goal_title="G", task_title="T", workspace=str(tmp_path))
    assert result.error is None
    assert result.content == "DONE"
