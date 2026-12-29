from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.core.errors import NotFoundError
from app.main import create_app


@pytest.fixture
def settings() -> Settings:
    # _env_file=None: tests must never read your real .env.
    return Settings(
        _env_file=None,
        environment="test",
        # Nothing listens on port 1: unit tests must not need a database.
        database_url=SecretStr("postgresql+asyncpg://nobody:nothing@127.0.0.1:1/none"),
        github_app_id=1,
        github_app_private_key_path=Path("/nonexistent.pem"),
        github_webhook_secret=SecretStr("x" * 32),
    )


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    app = create_app(settings)

    # Routes that exist only in tests, to exercise the error handling.
    @app.get("/_test/missing")
    async def missing() -> None:
        raise NotFoundError("No such review")

    @app.get("/_test/crash")
    async def crash() -> None:
        raise RuntimeError("secret internal detail")

    @app.get("/_test/number/{value}")
    async def number(value: int) -> int:
        return value

    return app


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as client:
        yield client
