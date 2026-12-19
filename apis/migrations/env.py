"""Async Alembic migration environment reading effective_database_url from Settings."""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from knowledgeos.adapters.repository.db_models import Base
from knowledgeos.adapters.repository.postgres_repo import to_asyncpg_url_and_args
from knowledgeos.config import Settings

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url, _ = to_asyncpg_url_and_args(Settings().effective_database_url)
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    raw_url = Settings().effective_database_url
    if not raw_url:
        raise RuntimeError("No database URL configured (DATABASE_URL or AWS_RDS_*).")
    url, connect_args = to_asyncpg_url_and_args(raw_url)
    engine = create_async_engine(url, connect_args=connect_args)
    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
