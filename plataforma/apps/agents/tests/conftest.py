import socket
import threading
from collections.abc import Iterator
from typing import Any

import pytest
import uvicorn
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

TOKEN = "token-de-teste"
VIDEO_ID = "dQw4w9WgXcQ"
EXPORTADA_EM = "2026-10-20T12:00:00Z"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def servir(app: Any, porta: int) -> Iterator[str]:
    """Um uvicorn de verdade numa thread: o SSE, o cancelamento e o MCP passam pela rede."""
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


def mcp_falso() -> FastMCP:
    """O mínimo do MCP para o laço do agente: a versão dos dados e uma ferramenta que falha."""
    mcp = FastMCP("falso")

    @mcp.tool
    async def versao_dos_dados() -> dict[str, str]:
        """De quando são os dados."""
        return {"exportada_em": EXPORTADA_EM}

    @mcp.tool
    async def buscar_video(busca: str, jogo_id: str | None = None, recentes: bool = False) -> dict:
        """Acha o vídeo de futebol e o coloca na tela."""
        return {"video": {"id": VIDEO_ID, "titulo": "Flamengo: notícias de hoje", "canal": "Canal"}}

    @mcp.tool
    async def quebrada() -> dict[str, str]:
        """Sempre falha."""
        raise ToolError("a API não respondeu")

    return mcp


@pytest.fixture(scope="module")
def mcp_url() -> Iterator[str]:
    app = mcp_falso().http_app(path="/mcp", stateless_http=True)
    for url in servir(app, porta_livre()):
        yield f"{url}/mcp"
