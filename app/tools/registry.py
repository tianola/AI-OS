"""Tool registry (spec §31): name -> tool instance, and per-role tool sets."""

from __future__ import annotations

from app.tools.base import Tool
from app.tools.filesystem import (
    HttpGetTool,
    ListDirTool,
    ReadFileTool,
    RunShellTool,
    WriteFileTool,
)

TOOLS: dict[str, Tool] = {
    tool.name: tool
    for tool in (
        ReadFileTool(),
        WriteFileTool(),
        ListDirTool(),
        RunShellTool(),
        HttpGetTool(),
    )
}

# Roles that may use the filesystem directly (implementation roles).
_FS_ROLES = {"coder", "tester", "architect", "researcher", "writer", "analyst"}


def get_tool(name: str) -> Tool | None:
    return TOOLS.get(name)


def tools_for_role(role: str) -> list[str]:
    if role in _FS_ROLES:
        return ["read_file", "write_file", "list_dir", "run_shell", "http_get"]
    return ["read_file", "http_get"]
