"""FastAPI application (spec §25). Structured logging + audit fields throughout."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import settings

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("ai-os starting (env=%s)", settings.app_env)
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

    from app.api.routes import approvals, goals, health, projects, runs, scheduler, tasks

    app.include_router(health.router)
    app.include_router(goals.router)
    app.include_router(tasks.router)
    app.include_router(runs.router)
    app.include_router(approvals.router)
    app.include_router(scheduler.router)
    app.include_router(projects.router)
    return app


app = create_app()
