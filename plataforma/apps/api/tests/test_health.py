import asyncio
import time

import pytest
from httpx import AsyncClient

from soccer_hub_api.db import create_engine, database_is_up
from soccer_hub_api.main import create_app

from .conftest import running, settings_for

pytestmark = pytest.mark.anyio

# Porta 1 no loopback: a conexão é recusada na hora, sem esperar o timeout.
UNREACHABLE_DATABASE = "postgresql+psycopg://u:p@127.0.0.1:1/soccer_hub_test"


async def test_health_reports_ok_when_the_database_answers(client: AsyncClient) -> None:
    response = await client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


async def test_health_is_503_when_the_database_is_down() -> None:
    async with running(create_app(settings_for(UNREACHABLE_DATABASE))) as http:
        response = await http.get("/api/health")
    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "database": "unavailable"}


async def test_routes_live_under_the_api_prefix(client: AsyncClient) -> None:
    assert (await client.get("/health")).status_code == 404


async def test_health_check_gives_up_on_a_database_that_never_answers() -> None:
    # Aceita a conexão e nunca responde: só o teto da checagem inteira tira a API da espera.
    async def silent(_reader: asyncio.StreamReader, _writer: asyncio.StreamWriter) -> None:
        await asyncio.sleep(3600)

    server = await asyncio.start_server(silent, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    engine = create_engine(f"postgresql+psycopg://u:p@127.0.0.1:{port}/soccer_hub_test")
    try:
        started = time.perf_counter()
        assert await database_is_up(engine, timeout=0.5) is False
        assert time.perf_counter() - started < 2
    finally:
        await engine.dispose()
        server.close()
