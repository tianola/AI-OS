"""Health + metrics endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import func, select

from app.models.db import SessionLocal
from app.models.entities import AgentRun, Goal, Task
from app.models.schemas import HealthOut, MetricsOut

router = APIRouter(tags=["ops"])


def _db_ok() -> bool:
    try:
        with SessionLocal() as db:
            db.execute(select(func.now()))
        return True
    except Exception:  # noqa: BLE001
        return False


def _redis_ok() -> bool:
    try:
        import redis

        r = redis.Redis.from_url("redis://localhost:6379/0", socket_timeout=1.5)
        return bool(r.ping())
    except Exception:  # noqa: BLE001
        return False


def _gateway_ok() -> str:
    import httpx

    from app.config.settings import settings

    try:
        r = httpx.get(f"{settings.llm_base_url.rstrip('/')}/models", timeout=5)
        if r.status_code < 500:
            return "up"
        return f"http {r.status_code}"
    except Exception:  # noqa: BLE001
        return "down"


@router.get("/health", response_model=HealthOut)
def health() -> HealthOut:
    return HealthOut(
        status="ok",
        database="ok" if _db_ok() else "error",
        redis="ok" if _redis_ok() else "error",
        gateway=_gateway_ok(),
    )


@router.get("/metrics", response_model=MetricsOut)
def metrics() -> MetricsOut:
    with SessionLocal() as db:
        goals_total = db.scalar(select(func.count()).select_from(Goal)) or 0
        goals_completed = (
            db.scalar(select(func.count()).select_from(Goal).where(Goal.status == "completed")) or 0
        )
        goals_failed = (
            db.scalar(select(func.count()).select_from(Goal).where(Goal.status == "failed")) or 0
        )
        tasks_total = db.scalar(select(func.count()).select_from(Task)) or 0
        tasks_completed = (
            db.scalar(select(func.count()).select_from(Task).where(Task.status == "completed")) or 0
        )
        runs_total = db.scalar(select(func.count()).select_from(AgentRun)) or 0
        usage = db.execute(select(AgentRun.token_usage)).scalars().all()
        token_usage_total: dict[str, int] = {}
        cost = 0.0
        for u in usage:
            if isinstance(u, dict):
                for k, v in u.items():
                    if isinstance(v, (int, float)):
                        token_usage_total[k] = token_usage_total.get(k, 0) + int(v)
        cost = sum(db.scalars(select(AgentRun.cost_usd)))
    return MetricsOut(
        goals_total=goals_total,
        goals_completed=goals_completed,
        goals_failed=goals_failed,
        tasks_total=tasks_total,
        tasks_completed=tasks_completed,
        runs_total=runs_total,
        token_usage_total=token_usage_total,
        cost_usd_total=float(cost or 0.0),
    )
