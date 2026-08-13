"""Dashboard router with HTMX + SSE for live ops view (M16)."""
from __future__ import annotations

import asyncio
import json
from datetime import datetime
from typing import AsyncIterator

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entities import Goal, Task, Approval, Run
from app.models.schemas import MetricsOut
from app.config.settings import settings

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_db():
    from app.models.db import SessionLocal
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def goal_status_badge(status: str) -> str:
    colors = {
        "pending": "#6b7280", "running": "#3b82f6", "completed": "#22c55e",
        "failed": "#ef4444", "paused": "#f59e0b",
    }
    color = colors.get(status, "#6b7280")
    return f'<span style="background:{color};color:white;padding:2px 8px;border-radius:12px;font-size:12px">{status}</span>'


def task_status_badge(status: str) -> str:
    colors = {
        "pending": "#6b7280", "running": "#3b82f6", "completed": "#22c55e",
        "failed": "#ef4444", "blocked": "#f59e0b",
    }
    color = colors.get(status, "#6b7280")
    return f'<span style="background:{color};color:white;padding:2px 8px;border-radius:12px;font-size:12px">{status}</span>'


# ---------------------------------------------------------------------------
# Page routes (HTMX-boosted HTML)
# ---------------------------------------------------------------------------

@router.get("/", response_class=HTMLResponse)
async def dashboard_home(request: Request):
    return _layout("AI OS Dashboard", """
    <div hx-get="/dashboard/widgets/goals" hx-trigger="load, every 5s" hx-swap="innerHTML">
        <p>Loading goals...</p>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin-top:1rem">
        <div hx-get="/dashboard/widgets/tasks" hx-trigger="load, every 5s" hx-swap="innerHTML">
            <p>Loading tasks...</p>
        </div>
        <div hx-get="/dashboard/widgets/approvals" hx-trigger="load, every 5s" hx-swap="innerHTML">
            <p>Loading approvals...</p>
        </div>
    </div>
    <div hx-get="/dashboard/widgets/metrics" hx-trigger="load, every 10s" hx-swap="innerHTML" style="margin-top:1rem">
        <p>Loading metrics...</p>
    </div>
    <div style="margin-top:1rem">
        <a href="/dashboard/events" target="_blank" style="color:#3b82f6;font-size:12px">🔴 Live Event Stream (SSE)</a>
    </div>
    """)


@router.get("/widgets/goals")
async def goals_widget(request: Request):
    from app.models.db import SessionLocal
    db = SessionLocal()
    try:
        goals = db.query(Goal).order_by(Goal.created_at.desc()).limit(20).all()
        rows = ""
        for g in goals:
            rows += f"""
            <tr>
                <td style="padding:6px;border-bottom:1px solid #333">{g.title[:40]}</td>
                <td style="padding:6px;border-bottom:1px solid #333">{goal_status_badge(g.status)}</td>
                <td style="padding:6px;border-bottom:1px solid #333;font-size:12px;color:#9ca3af">{g.created_at.strftime('%H:%M:%S')}</td>
            </tr>"""
        return f"""
        <div style="background:#1a1a2e;border:1px solid #333;border-radius:8px;padding:1rem">
            <h3 style="margin:0 0 0.5rem;color:#e5e7eb">Goals</h3>
            <table style="width:100%;color:#d1d5db;font-size:13px">{rows or '<tr><td colspan=3 style="padding:8px;color:#6b7280">No goals yet</td></tr>'}</table>
        </div>"""
    finally:
        db.close()


@router.get("/widgets/tasks")
async def tasks_widget(request: Request):
    from app.models.db import SessionLocal
    db = SessionLocal()
    try:
        tasks = db.query(Task).order_by(Task.created_at.desc()).limit(20).all()
        rows = ""
        for t in tasks:
            rows += f"""
            <tr>
                <td style="padding:6px;border-bottom:1px solid #333">{t.title[:30]}</td>
                <td style="padding:6px;border-bottom:1px solid #333">{task_status_badge(t.status)}</td>
                <td style="padding:6px;border-bottom:1px solid #333;font-size:12px;color:#9ca3af">{t.role}</td>
            </tr>"""
        return f"""
        <div style="background:#1a1a2e;border:1px solid #333;border-radius:8px;padding:1rem">
            <h3 style="margin:0 0 0.5rem;color:#e5e7eb">Tasks</h3>
            <table style="width:100%;color:#d1d5db;font-size:13px">{rows or '<tr><td colspan=3 style="padding:8px;color:#6b7280">No tasks yet</td></tr>'}</table>
        </div>"""
    finally:
        db.close()


@router.get("/widgets/approvals")
async def approvals_widget(request: Request):
    from app.models.db import SessionLocal
    db = SessionLocal()
    try:
        approvals = db.query(Approval).filter(Approval.status == "pending").order_by(Approval.created_at.desc()).limit(10).all()
        rows = ""
        for a in approvals:
            rows += f"""
            <tr>
                <td style="padding:6px;border-bottom:1px solid #333;font-size:12px">{a.action}</td>
                <td style="padding:6px;border-bottom:1px solid #333;font-size:12px;color:#f59e0b">pending</td>
                <td style="padding:6px;border-bottom:1px solid #333">
                    <form hx-post="/api/approvals/{a.id}/approve" hx-swap="none" style="display:inline">
                        <button style="background:#22c55e;color:white;border:none;padding:2px 8px;border-radius:4px;cursor:pointer;font-size:11px">✓</button>
                    </form>
                    <form hx-post="/api/approvals/{a.id}/reject" hx-swap="none" style="display:inline">
                        <button style="background:#ef4444;color:white;border:none;padding:2px 8px;border-radius:4px;cursor:pointer;font-size:11px">✗</button>
                    </form>
                </td>
            </tr>"""
        return f"""
        <div style="background:#1a1a2e;border:1px solid #333;border-radius:8px;padding:1rem">
            <h3 style="margin:0 0 0.5rem;color:#e5e7eb">Pending Approvals</h3>
            <table style="width:100%;color:#d1d5db;font-size:13px">{rows or '<tr><td colspan=3 style="padding:8px;color:#6b7280">No pending approvals</td></tr>'}</table>
        </div>"""
    finally:
        db.close()


@router.get("/widgets/metrics")
async def metrics_widget(request: Request):
    from app.models.db import SessionLocal
    db = SessionLocal()
    try:
        total_goals = db.query(func.count(Goal.id)).scalar() or 0
        completed_goals = db.query(func.count(Goal.id)).filter(Goal.status == "completed").scalar() or 0
        failed_goals = db.query(func.count(Goal.id)).filter(Goal.status == "failed").scalar() or 0
        total_tasks = db.query(func.count(Task.id)).scalar() or 0
        completed_tasks = db.query(func.count(Task.id)).filter(Task.status == "completed").scalar() or 0
        total_runs = db.query(func.count(Run.id)).scalar() or 0
        return f"""
        <div style="background:#1a1a2e;border:1px solid #333;border-radius:8px;padding:1rem">
            <h3 style="margin:0 0 0.5rem;color:#e5e7eb">Metrics</h3>
            <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:1rem;color:#d1d5db;font-size:13px">
                <div style="text-align:center;padding:0.5rem;background:#0f0f1a;border-radius:6px">
                    <div style="font-size:24px;font-weight:bold;color:#3b82f6">{total_goals}</div>
                    <div>Total Goals</div>
                </div>
                <div style="text-align:center;padding:0.5rem;background:#0f0f1a;border-radius:6px">
                    <div style="font-size:24px;font-weight:bold;color:#22c55e">{completed_goals}</div>
                    <div>Completed</div>
                </div>
                <div style="text-align:center;padding:0.5rem;background:#0f0f1a;border-radius:6px">
                    <div style="font-size:24px;font-weight:bold;color:#ef4444">{failed_goals}</div>
                    <div>Failed</div>
                </div>
                <div style="text-align:center;padding:0.5rem;background:#0f0f1a;border-radius:6px">
                    <div style="font-size:24px;font-weight:bold;color:#8b5cf6">{total_tasks}</div>
                    <div>Total Tasks</div>
                </div>
                <div style="text-align:center;padding:0.5rem;background:#0f0f1a;border-radius:6px">
                    <div style="font-size:24px;font-weight:bold;color:#22c55e">{completed_tasks}</div>
                    <div>Tasks Done</div>
                </div>
                <div style="text-align:center;padding:0.5rem;background:#0f0f1a;border-radius:6px">
                    <div style="font-size:24px;font-weight:bold;color:#f59e0b">{total_runs}</div>
                    <div>Total Runs</div>
                </div>
            </div>
        </div>"""
    finally:
        db.close()


# ---------------------------------------------------------------------------
# SSE live event stream
# ---------------------------------------------------------------------------

@router.get("/events")
async def event_stream(request: Request):
    async def sse_generator() -> AsyncIterator[str]:
        from app.events.bus import event_bus
        pubsub = event_bus.subscribe("ai-os-events")
        while True:
            msg = pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if msg:
                data = msg.get("data", "")
                yield f"data: {data}\n\n"
            else:
                yield f": keepalive\n\n"
            await asyncio.sleep(1)

    return StreamingResponse(
        sse_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ---------------------------------------------------------------------------
# Layout helper
# ---------------------------------------------------------------------------

def _layout(title: str, content: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <script src="https://unpkg.com/htmx.org@1.9.10"></script>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f0f1a; color: #e5e7eb; padding: 1rem; }}
        h1 {{ color: #e5e7eb; margin-bottom: 1rem; font-size: 1.5rem; }}
        .nav {{ margin-bottom: 1rem; padding: 0.5rem; background: #1a1a2e; border-radius: 6px; }}
        .nav a {{ color: #3b82f6; text-decoration: none; margin-right: 1rem; font-size: 14px; }}
    </style>
</head>
<body>
    <h1>{title}</h1>
    <div class="nav">
        <a href="/dashboard">Dashboard</a>
        <a href="/dashboard/widgets/goals">Goals</a>
        <a href="/dashboard/widgets/tasks">Tasks</a>
        <a href="/docs">API Docs</a>
    </div>
    {content}
</body>
</html>"""