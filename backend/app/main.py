"""Application factory: the one place where the app is assembled."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI

from app import models  # noqa: F401  (registers every table)
from app.core.config import Settings, get_settings
from app.core.db import Database
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.middleware.request_context import RequestContextMiddleware
from app.modules.health.router import router as health_router

logger = structlog.stdlib.get_logger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.db = Database(settings.database_url.get_secret_value())
        logger.info("startup", environment=settings.environment)
        try:
            yield
        finally:
            await app.state.db.close()
            logger.info("shutdown")

    app = FastAPI(title="RepoMind API", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.add_middleware(RequestContextMiddleware)
    register_error_handlers(app)
    app.include_router(health_router)
    return app
