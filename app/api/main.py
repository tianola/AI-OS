"""FastAPI application (spec §25). Structured logging + audit fields throughout."""

from __future__ import annotations

import logging
import structlog
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import settings

structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.dev.set_exc_info,
        structlog.processors.JSONRenderer() if settings.is_production else structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

# Replace stdlib root logger
root_logger = structlog.get_logger()
logging.basicConfig(format="%(message)s", level=getattr(logging, settings.log_level))
logging.root = structlog.stdlib.wrap_logger(logging.root)

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("ai-os starting", env=settings.app_env, version="0.3.0")
    yield
    logger.info("ai-os shutting down")


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI OS API",
        description="Autonomous Multi-Agent AI OS — orchestration API",
        version="0.3.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    if settings.api_key:
        from fastapi.responses import JSONResponse

        from app.security.api_auth import require_api_key

        @app.middleware("http")
        async def api_key_middleware(request: Request, call_next):
            try:
                await require_api_key(request)
            except HTTPException as exc:
                return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
            return await call_next(request)

    from app.api.routes import approvals, dashboard, goals, health, projects, runs, scheduler, tasks

    app.include_router(health.router)
    app.include_router(goals.router)
    app.include_router(tasks.router)
    app.include_router(runs.router)
    app.include_router(approvals.router)
    app.include_router(scheduler.router)
    app.include_router(projects.router)
    app.include_router(dashboard.router)
    return app


app = create_app()
