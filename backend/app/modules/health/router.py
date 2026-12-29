"""Health checks: is the process up, and can it do useful work?"""

from typing import Literal

import structlog
from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from app.core.db import Database
from app.core.errors import ServiceUnavailableError

logger = structlog.stdlib.get_logger(__name__)
router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


@router.get("/healthz")
async def healthz() -> HealthResponse:
    return HealthResponse()


@router.get("/readyz")
async def readyz(request: Request) -> HealthResponse:
    db: Database = request.app.state.db
    try:
        await db.ping()
    except (SQLAlchemyError, OSError, TimeoutError) as exc:
        logger.warning("database_unavailable", error=type(exc).__name__)
        raise ServiceUnavailableError("Database is unavailable") from exc
    return HealthResponse()
