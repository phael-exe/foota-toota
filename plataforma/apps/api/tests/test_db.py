"""O engine sem banco nenhum: a URL do Cloud SQL e o tamanho do pool (ADR 0018)."""

import pytest
from sqlalchemy.pool import QueuePool

from soccer_hub_api.db import MAX_OVERFLOW, POOL_SIZE, create_engine
from soccer_hub_api.settings import parse_database_url

# A forma da URL que o infra/cloudsql.tf grava no segredo database-url-cloudsql.
SOCKET = "/cloudsql/smart-soccer-hub:us-central1:soccer-hub-pg"
CLOUDSQL_URL = f"postgresql+psycopg://soccer_hub:senha@/soccer_hub?host={SOCKET}"

pytestmark = pytest.mark.anyio


def test_the_cloud_sql_socket_url_passes_the_api_rule() -> None:
    assert parse_database_url({"DATABASE_URL": CLOUDSQL_URL}) == CLOUDSQL_URL


async def test_the_cloud_sql_url_connects_through_the_socket_directory() -> None:
    # O psycopg conecta em <host>/.s.PGSQL.5432 quando o host é um diretório: o arquivo que o
    # Cloud Run cria ao montar o volume do Cloud SQL.
    engine = create_engine(CLOUDSQL_URL)
    try:
        _, kwargs = engine.dialect.create_connect_args(engine.url)
        assert kwargs["host"] == SOCKET
        assert kwargs["dbname"] == "soccer_hub"
        assert "port" not in kwargs
    finally:
        await engine.dispose()


async def test_the_pool_fits_two_api_instances_in_the_cloud_sql_connections() -> None:
    # 2 instâncias x (POOL_SIZE + MAX_OVERFLOW) + o job + as 3 reservadas < 25 (infra/cloudsql.tf).
    assert 2 * (POOL_SIZE + MAX_OVERFLOW) + 1 + 3 < 25
    engine = create_engine("postgresql+psycopg://u:p@127.0.0.1:1/soccer_hub_test")
    try:
        # O engine assíncrono usa o AsyncAdaptedQueuePool, uma subclasse do QueuePool
        assert isinstance(engine.pool, QueuePool)
        assert engine.pool.size() == POOL_SIZE
    finally:
        await engine.dispose()
