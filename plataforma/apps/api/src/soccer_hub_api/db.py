"""Acesso ao Postgres da plataforma. A API é a única dona deste banco (ADR 0002)."""

import asyncio

import structlog
from sqlalchemy import MetaData, text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.orm import DeclarativeBase

logger = structlog.get_logger("soccer_hub_api.db")

# Nomes estáveis para índices e restrições: sem isso, o Alembic gera nomes diferentes em cada
# banco, e uma migration que remove uma restrição pelo nome quebra em outro ambiente.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


CONNECT_TIMEOUT_SECONDS = 3
# Teto da checagem inteira: conexão, espera por vaga no pool e a consulta num banco travado.
HEALTH_CHECK_TIMEOUT_SECONDS = 2.0
# Até 8 conexões por processo. A API roda em até 2 instâncias: 16 cabem nas 25 do Cloud SQL e nas
# 40 da VM, com folga para o job de migration e o admin (a conta inteira no infra/cloudsql.tf).
POOL_SIZE = 5
MAX_OVERFLOW = 3


def create_engine(database_url: str) -> AsyncEngine:
    return create_async_engine(
        database_url,
        pool_size=POOL_SIZE,
        max_overflow=MAX_OVERFLOW,
        # Descarta conexões que o banco fechou (reinício, failover) antes de usá-las.
        pool_pre_ping=True,
        connect_args={"connect_timeout": CONNECT_TIMEOUT_SECONDS},
    )


async def database_is_up(
    engine: AsyncEngine, timeout: float = HEALTH_CHECK_TIMEOUT_SECONDS
) -> bool:
    try:
        async with asyncio.timeout(timeout), engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except Exception as error:
        # Só o tipo: a mensagem do driver pode trazer o endereço e o usuário do banco.
        logger.warning("banco indisponível", error_type=type(error).__name__)
        return False
    return True
