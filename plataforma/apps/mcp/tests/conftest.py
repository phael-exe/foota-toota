from collections.abc import AsyncIterator
from pathlib import Path

import httpx2
import pytest
from fastmcp import Client

from soccer_hub_api.main import create_app as create_api
from soccer_hub_api.settings import Settings as ApiSettings
from soccer_hub_mcp.api import ClienteDaApi
from soccer_hub_mcp.servidor import criar_servidor

# As rotas de futebol não usam o banco: a porta recusada mostra que o MCP não depende dele.
SEM_BANCO = "postgresql+psycopg://u:p@127.0.0.1:1/soccer_hub_test"
AMOSTRA = Path(__file__).resolve().parents[2] / "api" / "amostra"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


VIDEO = {
    "id": "dQw4w9WgXcQ",
    "snippet": {
        "title": "Flamengo: notícias de hoje",
        "channelTitle": "Canal de Teste",
        "publishedAt": "2026-10-19T03:00:00Z",
        "liveBroadcastContent": "none",
    },
    "contentDetails": {"duration": "PT8M30S"},
    "status": {"embeddable": True, "privacyStatus": "public"},
}


def youtube_falso(pedido: httpx2.Request) -> httpx2.Response:
    """O YouTube em memória: a busca acha o mesmo vídeo, e a conferência o descreve."""
    if pedido.url.path.endswith("/search"):
        return httpx2.Response(200, json={"items": [{"id": {"videoId": VIDEO["id"]}}]})
    return httpx2.Response(200, json={"items": [VIDEO]})


@pytest.fixture
async def api_transport() -> AsyncIterator[httpx2.ASGITransport]:
    """A API de verdade, com a amostra, sem rede: o MCP lê dela como leria no Cloud Run."""
    app = create_api(
        ApiSettings.model_validate(
            {
                "APP_ENV": "local",
                "LOG_LEVEL": "warning",
                "DATABASE_URL": SEM_BANCO,
                "APP_URL": "http://localhost:3000",
                "AUTH_SECRET": "teste-" + "x" * 32,
                "GOOGLE_CLIENT_ID": "cliente",
                "GOOGLE_CLIENT_SECRET": "segredo",
                "FUTEBOL_FONTE": str(AMOSTRA),
                "YOUTUBE_API_KEY": "chave-de-teste",
            }
        ),
        transporte_do_youtube=httpx2.MockTransport(youtube_falso),
    )
    async with app.router.lifespan_context(app):
        yield httpx2.ASGITransport(app=app)


@pytest.fixture
async def mcp(api_transport: httpx2.ASGITransport) -> AsyncIterator[Client]:
    api = ClienteDaApi("http://api", api_transport)
    async with Client(criar_servidor(api)) as client:
        yield client
    await api.fechar()
