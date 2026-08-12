"""Live smoke test: coder agent tool loop against the real gateway.

Creates a scratch workspace, asks the coder to read a file and answer a
question about it, and reports whether the TOOL_CALL protocol worked.
"""

from __future__ import annotations

import os
import tempfile

from app.agents.base import AgentBase
from app.models.db import SessionLocal
from app.models.entities import ToolCall


def main() -> None:
    root = tempfile.mkdtemp(prefix="aios-live-")
    with open(os.path.join(root, "message.txt"), "w", encoding="utf-8") as fh:
        fh.write("The secret number is 42.")

    agent = AgentBase("coder")
    result = agent.run(
        task_id="live-smoke",
        goal_title="Read a file",
        task_title="Use read_file to read message.txt and report the secret number",
        workspace=root,
        tools=["read_file", "list_dir"],
    )
    print("ROLE:", result.role)
    print("ERROR:", result.error)
    print("CONTENT:", (result.content or "")[:600])
    with SessionLocal() as db:
        calls = db.query(ToolCall).filter_by(tool_name="read_file").all()
        print("READ_FILE_CALLS:", len(calls))
        print("LAST_SUMMARY:", calls[-1].result.get("summary") if calls else None)
    ok = result.error is None and "42" in (result.content or "") and len(calls) >= 1
    print("LIVE_TOOL_LOOP:", "PASS" if ok else "FAIL")


if __name__ == "__main__":
    main()
