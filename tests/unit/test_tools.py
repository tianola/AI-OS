"""Filesystem tool sandboxing + approval gate."""

from __future__ import annotations

import pytest

from app.approvals.service import request_approval
from app.tools.registry import TOOLS, get_tool


@pytest.fixture
def workspace(tmp_path):
    (tmp_path / "notes.txt").write_text("hello world")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.txt").write_text("deep")
    return str(tmp_path)


def test_read_write_list(workspace):
    assert get_tool("read_file").execute({"path": "notes.txt"}, workspace).output == "hello world"
    w = get_tool("write_file").execute({"path": "a/b/c.txt", "content": "data"}, workspace)
    assert w.ok
    listing = get_tool("list_dir").execute({"path": ".", "depth": 3}, workspace).output
    assert "notes.txt" in listing and "c.txt" in listing


def test_sandbox_escape_rejected(workspace):
    r = get_tool("read_file").execute({"path": "../outside.txt"}, workspace)
    assert not r.ok
    assert "sandbox" in r.error
    r = get_tool("write_file").execute({"path": "/etc/evil", "content": "x"}, workspace)
    assert not r.ok
    assert "sandbox" in r.error


def test_unknown_tool():
    assert get_tool("definitely_not_a_tool") is None
    assert {"read_file", "write_file", "list_dir", "run_shell", "http_get"} <= set(TOOLS)


def test_sensitive_tool_blocked_without_permission(monkeypatch):
    # No project permission -> requires approval (autonomy on)
    monkeypatch.setattr("app.config.settings.settings.autonomy_enabled", True)
    allowed, msg = request_approval(project_id="nonexistent-project", goal_id=None, action="tool.run_shell", reason="test")
    assert not allowed
    assert "APPROVAL_REQUIRED" in msg


def test_sensitive_tool_blocked_when_autonomy_disabled(monkeypatch):
    monkeypatch.setattr("app.config.settings.settings.autonomy_enabled", False)
    allowed, _ = request_approval(project_id=None, goal_id=None, action="tool.run_shell", reason="test")
    assert not allowed
