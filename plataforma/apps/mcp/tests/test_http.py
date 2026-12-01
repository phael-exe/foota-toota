"""O MCP pelo transporte de verdade: o uvicorn, o /health e o cliente pela rede."""

import asyncio
import socket
import threading
from collections.abc import Iterator

import httpx2
import pytest
import uvicorn
from fastmcp import Client

from soccer_hub_mcp.app import create_app
from soccer_hub_mcp.settings import Settings

pytestmark = pytest.mark.anyio


def _porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def servidor(api_transport: httpx2.ASGITransport) -> Iterator[str]:
    settings = Settings(MCP_API_URL="http://api", LOG_LEVEL="warning")  # pyright: ignore[reportArgumentType]
    app = create_app(settings, transporte_da_api=api_transport)
    porta = _porta_livre()
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=porta, log_config=None, loop="asyncio")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        threading.Event().wait(0.02)
    yield f"http://127.0.0.1:{porta}"
    server.should_exit = True
    thread.join(timeout=5)


async def test_health_e_as_ferramentas_pela_rede(servidor: str) -> None:
    async with httpx2.AsyncClient() as http:
        assert (await http.get(f"{servidor}/health")).json() == {"status": "ok"}
    async with Client(f"{servidor}/mcp") as cliente:
        nomes = {t.name for t in await cliente.list_tools()}
        assert "buscar_time" in nomes
        resultado = await asyncio.wait_for(cliente.call_tool("ligas", {}), timeout=10)
        assert resultado.structured_content and resultado.structured_content["ligas"]
