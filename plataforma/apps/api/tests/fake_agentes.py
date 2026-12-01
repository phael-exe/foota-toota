"""Um serviço de agentes falso por HTTP: o outro lado da rota do chat.

A última pergunta escolhe o comportamento: `[trava]` não termina, `[corta]` fecha sem o evento
final, `[503]` recusa o run, `[video]` faz a busca de vídeo antes de responder. Sem marca,
responde um run completo, com um `: ping` no meio.
"""

import asyncio
import json
import threading
import time
from collections.abc import AsyncIterator
from typing import Any

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse

# O que os agentes mandam à tela quando a busca de vídeo acha um (ADR 0014).
VIDEO = {"video_id": "dQw4w9WgXcQ", "titulo": "Flamengo: notícias de hoje", "canal": "Canal"}


def _data(evento: dict[str, Any]) -> str:
    return f"data: {json.dumps(evento)}\n\n"


class FakeAgentes:
    def __init__(self) -> None:
        self.base_url = ""
        self.reset()

    def reset(self) -> None:
        self.pedidos: list[dict[str, Any]] = []
        self.cabecalhos: list[dict[str, str]] = []
        self.cancelados = 0

    def app(self) -> FastAPI:
        app = FastAPI()

        @app.post("/agentes/futebol")
        async def rodar(request: Request) -> Response:
            corpo = await request.json()
            self.pedidos.append(corpo)
            self.cabecalhos.append(dict(request.headers))
            pergunta = corpo["messages"][-1]["content"]
            if "[503]" in pergunta:
                return JSONResponse({"error": "ferramentas_indisponiveis"}, status_code=503)
            ids = {"threadId": corpo["threadId"], "runId": corpo["runId"]}
            # Um id de mensagem por run, como os agentes de verdade (um uuid a cada resposta).
            mensagem_id = f"resposta-{len(self.pedidos)}"

            async def gerar() -> AsyncIterator[str]:
                yield _data({"type": "RUN_STARTED", **ids})
                if "[corta]" in pergunta:
                    return
                if "[trava]" in pergunta:
                    try:
                        await asyncio.sleep(60)
                    except asyncio.CancelledError:
                        self.cancelados += 1
                        raise
                yield ": ping\n\n"
                if "[video]" in pergunta:
                    for evento in (
                        {
                            "type": "TOOL_CALL_START",
                            "toolCallId": "t1",
                            "toolCallName": "buscar_video",
                        },
                        {"type": "TOOL_CALL_ARGS", "toolCallId": "t1", "delta": "{}"},
                        {"type": "TOOL_CALL_END", "toolCallId": "t1"},
                        {
                            "type": "TOOL_CALL_RESULT",
                            "messageId": "r1",
                            "toolCallId": "t1",
                            "content": json.dumps({"video": VIDEO}),
                        },
                    ):
                        yield _data(evento)
                yield _data(
                    {"type": "TEXT_MESSAGE_START", "messageId": mensagem_id, "role": "assistant"}
                )
                yield _data(
                    {"type": "TEXT_MESSAGE_CONTENT", "messageId": mensagem_id, "delta": "Oi!"}
                )
                yield _data({"type": "TEXT_MESSAGE_END", "messageId": mensagem_id})
                yield _data({"type": "RUN_FINISHED", **ids})

            return StreamingResponse(gerar(), media_type="text/event-stream")

        return app


def serve(fake: FakeAgentes) -> uvicorn.Server:
    config = uvicorn.Config(fake.app(), host="127.0.0.1", port=0, log_config=None)
    server = uvicorn.Server(config)
    threading.Thread(target=server.run, daemon=True).start()
    deadline = time.monotonic() + 10
    while not server.started:
        if time.monotonic() > deadline:
            raise RuntimeError("os agentes falsos não subiram")
        time.sleep(0.05)
    fake.base_url = f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"
    return server
