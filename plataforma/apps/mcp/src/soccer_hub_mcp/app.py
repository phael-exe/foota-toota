"""O app HTTP do MCP: o transporte streamable HTTP sem estado em /mcp e o /health."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx2
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from soccer_hub_logs import configure_logging
from soccer_hub_mcp.api import ClienteDaApi
from soccer_hub_mcp.servidor import criar_servidor
from soccer_hub_mcp.settings import Settings


def create_app(
    settings: Settings, *, transporte_da_api: httpx2.AsyncBaseTransport | None = None
) -> Starlette:
    """`transporte_da_api` é para os testes ligarem o MCP na API sem rede."""
    configure_logging(settings.APP_ENV, settings.LOG_LEVEL)
    api = ClienteDaApi(str(settings.MCP_API_URL), transporte_da_api)
    # Sem estado: cada pedido é completo, e o Cloud Run pode mandar cada um a uma instância.
    mcp_app = criar_servidor(api).http_app(path="/mcp", stateless_http=True)

    @asynccontextmanager
    async def lifespan(app: Starlette) -> AsyncIterator[None]:
        async with mcp_app.lifespan(app):
            yield
        await api.fechar()

    async def health(_request: Request) -> JSONResponse:
        return JSONResponse({"status": "ok"})

    return Starlette(routes=[Route("/health", health), Mount("/", app=mcp_app)], lifespan=lifespan)
