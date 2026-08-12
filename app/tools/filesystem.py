"""Sandboxed filesystem tools (spec §31). Paths are resolved against the
workspace root; escaping the sandbox is rejected.
"""

from __future__ import annotations

import subprocess

import httpx

from app.tools.base import Tool, ToolError, ToolResult


def _resolve(workspace: str, rel: str) -> object:
    from pathlib import Path

    root = Path(workspace).resolve()
    target = (root / rel).resolve()
    if root != target and root not in target.parents:
        raise ToolError(f"path escapes workspace sandbox: {rel}")
    return target


class ReadFileTool(Tool):
    name = "read_file"
    description = "Read a file from the workspace. Args: {path: str, max_chars?: int}"
    sensitive = False

    def execute(self, args: dict, workspace: str | None = None) -> ToolResult:
        if not workspace:
            return ToolResult(False, "no workspace configured", error="no_workspace")
        try:
            path = _resolve(workspace, args.get("path", ""))
            if not path.is_file():
                return ToolResult(False, f"not a file: {path}", error="not_found")
            max_chars = int(args.get("max_chars", 20000))
            content = path.read_text(encoding="utf-8", errors="replace")
            if len(content) > max_chars:
                content = content[:max_chars] + "\n...[truncated]"
            return ToolResult(True, content, data={"path": str(path), "bytes": len(content)})
        except ToolError as exc:
            return ToolResult(False, str(exc), error="sandbox")


class WriteFileTool(Tool):
    name = "write_file"
    description = "Write a file inside the workspace (creates parent dirs). Args: {path: str, content: str}"
    sensitive = False

    def execute(self, args: dict, workspace: str | None = None) -> ToolResult:
        if not workspace:
            return ToolResult(False, "no workspace configured", error="no_workspace")
        try:
            path = _resolve(workspace, args.get("path", ""))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(args.get("content", ""), encoding="utf-8")
            return ToolResult(True, f"wrote {path}", data={"path": str(path)})
        except ToolError as exc:
            return ToolResult(False, str(exc), error="sandbox")


class ListDirTool(Tool):
    name = "list_dir"
    description = "List directory contents (recursive up to depth). Args: {path: str, depth?: int}"
    sensitive = False

    def execute(self, args: dict, workspace: str | None = None) -> ToolResult:
        if not workspace:
            return ToolResult(False, "no workspace configured", error="no_workspace")
        try:
            path = _resolve(workspace, args.get("path", "."))
            if not path.is_dir():
                return ToolResult(False, f"not a directory: {path}", error="not_found")
            max_depth = min(int(args.get("depth", 1)), 3)
            rows: list[str] = []

            def walk(directory, level: int) -> None:
                if level > max_depth:
                    return
                for child in sorted(directory.iterdir())[:50]:
                    marker = "/" if child.is_dir() else ""
                    rows.append(f"{'  ' * (level - 1)}{child.name}{marker}")
                    if child.is_dir():
                        walk(child, level + 1)

            walk(path, 1)
            return ToolResult(True, "\n".join(rows) or "(empty)", data={"path": str(path)})
        except ToolError as exc:
            return ToolResult(False, str(exc), error="sandbox")


class RunShellTool(Tool):
    """Shell execution is gated (sensitive): requires explicit approval unless
    the autonomy policy grants it for the project."""

    name = "run_shell"
    description = "Run a shell command in the workspace. Args: {command: str, timeout_seconds?: int}"
    sensitive = True

    def execute(self, args: dict, workspace: str | None = None) -> ToolResult:
        if not workspace:
            return ToolResult(False, "no workspace configured", error="no_workspace")
        command = args.get("command", "")
        timeout = min(float(args.get("timeout_seconds", 30)), 120)
        try:
            proc = subprocess.run(
                command,
                shell=True,
                cwd=workspace,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            out = (proc.stdout or "")[-16000:]
            if proc.returncode != 0:
                out += f"\n[exit {proc.returncode}] {(proc.stderr or '')[-4000:]}"
            return ToolResult(proc.returncode == 0, out, data={"exit_code": proc.returncode})
        except subprocess.TimeoutExpired:
            return ToolResult(False, f"command timed out after {timeout}s", error="timeout")
        except Exception as exc:  # noqa: BLE001
            return ToolResult(False, str(exc), error="shell")


class HttpGetTool(Tool):
    """Read-only HTTP GET (sensitive: network egress)."""

    name = "http_get"
    description = "Fetch a URL (GET). Args: {url: str, timeout_seconds?: int}"
    sensitive = True

    def execute(self, args: dict, workspace: str | None = None) -> ToolResult:
        url = args.get("url", "")
        timeout = float(args.get("timeout_seconds", 15))
        try:
            resp = httpx.get(url, timeout=timeout, follow_redirects=True)
            text = resp.text[:20000]
            return ToolResult(resp.status_code < 400, text, data={"status_code": resp.status_code})
        except Exception as exc:  # noqa: BLE001
            return ToolResult(False, f"request failed: {exc}", error="http")
