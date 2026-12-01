"""Ambiente do Alembic, assíncrono como o resto da API."""

import asyncio
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy.engine import Connection

from soccer_hub_api import models  # noqa: F401  (registra as tabelas no metadata)
from soccer_hub_api.db import Base, create_engine
from soccer_hub_api.settings import parse_database_url

config = context.config

# Quem chama o Alembic pelo código (os testes) já configurou o logging e desliga este passo.
if config.config_file_name is not None and config.attributes.get("configure_logger", True):
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _database_url() -> str:
    # Com a regra da API para a URL: um driver errado para aqui, com a mensagem certa.
    return config.get_main_option("sqlalchemy.url") or parse_database_url(os.environ)


def run_migrations_offline() -> None:
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def _run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    engine = create_engine(_database_url())
    try:
        async with engine.connect() as connection:
            await connection.run_sync(_run_migrations)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
