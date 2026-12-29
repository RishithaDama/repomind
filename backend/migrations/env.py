"""Tells Alembic which database to use and which tables should exist."""

import asyncio
import logging

from alembic import context
from sqlalchemy import Connection
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.models import Base


def run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


async def main() -> None:
    # Tests pass their own URL; on the command line it comes from the settings.
    url = context.config.attributes.get("database_url")
    if url is None:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
        url = get_settings().database_url.get_secret_value()

    engine = create_async_engine(url, poolclass=NullPool)
    async with engine.connect() as connection:
        await connection.run_sync(run_migrations)
    await engine.dispose()


if context.is_offline_mode():
    raise SystemExit("Offline mode (--sql) is not supported")

asyncio.run(main())
