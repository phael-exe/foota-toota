"""Log de acesso da API, no lugar do access log do uvicorn.

O do uvicorn grava a URL com a query string e o IP do cliente, e a redação por nome de campo não
alcança texto livre. Aqui sai só o método, o template da rota (`/api/teams/{team_id}`, nunca o
valor), o status e a duração.
"""

import time
from typing import Any

import structlog
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = structlog.get_logger("soccer_hub_api.access")


class AccessLogMiddleware:
    # ASGI puro, e não BaseHTTPMiddleware: este não segura respostas em streaming (o SSE do chat).
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        started = time.perf_counter()
        status: dict[str, Any] = {"code": 500}

        async def send_with_status(message: Message) -> None:
            if message["type"] == "http.response.start":
                status["code"] = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_with_status)
        finally:
            # O roteador grava a rota encontrada no próprio scope.
            route = scope.get("route")
            logger.info(
                "requisição",
                method=scope["method"],
                route=getattr(route, "path", "sem rota"),
                status=status["code"],
                duration_ms=round((time.perf_counter() - started) * 1000, 1),
            )
