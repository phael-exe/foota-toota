"""Um YouTube falso, por HTTP, no lugar da YouTube Data API v3 no E2E (ADR 0014).

Fala as duas rotas que a API usa (`/youtube/v3/search` e `/youtube/v3/videos`) e devolve sempre o
mesmo vídeo, para o caminho inteiro do chat (agente → MCP → API → cartão na tela) rodar sem chave
e sem gastar cota. Só existe nos testes e no E2E.
"""

import threading
import time

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

VIDEO_ID = "dQw4w9WgXcQ"
TITULO = "Flamengo: notícias de hoje"
CANAL = "Canal de Teste"


async def busca(_request: Request) -> JSONResponse:
    return JSONResponse({"items": [{"id": {"videoId": VIDEO_ID}}]})


async def videos(_request: Request) -> JSONResponse:
    item = {
        "id": VIDEO_ID,
        "snippet": {
            "title": TITULO,
            "channelTitle": CANAL,
            "publishedAt": "2026-10-19T03:00:00Z",
            "liveBroadcastContent": "none",
        },
        "contentDetails": {"duration": "PT8M30S"},
        "status": {"embeddable": True, "privacyStatus": "public"},
    }
    return JSONResponse({"items": [item]})


def app() -> Starlette:
    return Starlette(
        routes=[
            Route("/youtube/v3/search", busca),
            Route("/youtube/v3/videos", videos),
            Route("/health", lambda _r: JSONResponse({"status": "ok"})),
        ]
    )


def serve(port: int = 0) -> uvicorn.Server:
    """Sobe o YouTube falso numa thread; devolve o servidor já escutando."""
    server = uvicorn.Server(
        uvicorn.Config(app(), host="127.0.0.1", port=port, log_config=None, access_log=False)
    )
    threading.Thread(target=server.run, daemon=True).start()
    deadline = time.monotonic() + 10
    while not server.started:
        if time.monotonic() > deadline:
            raise RuntimeError("o YouTube falso não subiu")
        time.sleep(0.05)
    return server


if __name__ == "__main__":
    # Para o E2E: `python tests/fake_youtube.py <porta>` sobe o YouTube e fica no ar.
    import sys

    serve(port=int(sys.argv[1]))
    threading.Event().wait()
