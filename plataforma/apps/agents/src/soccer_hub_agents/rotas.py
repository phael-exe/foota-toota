"""A rota do agente: recebe o run do AG-UI que a API monta e devolve os eventos em SSE.

Só a API chama esta rota. No Cloud Run, o serviço é privado e só a conta da API o invoca; em local,
a API manda o `AGENTS_TOKEN_INTERNO`.
"""

import asyncio
import contextlib
import hmac
import re
import time
from collections.abc import AsyncGenerator, AsyncIterator

import structlog
from ag_ui.core import BaseEvent, RunAgentInput, RunErrorEvent
from ag_ui.encoder import EventEncoder
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse
from pydantic import ValidationError

from soccer_hub_agents.contrato import (
    Contexto,
    EntradaInvalida,
    FabricaDeExecutor,
    mensagem_de_erro,
)
from soccer_hub_agents.guardrails import Filtro, pergunta_e_anterior, recusar
from soccer_hub_agents.settings import Settings

logger = structlog.get_logger("soccer_hub_agents")

# Os tempos diminuem de fora para dentro: a API dá 90 s ao chat, e o agente para antes.
TETO_DO_RUN_SEGUNDOS = 75.0
# Um comentário SSE a cada intervalo sem evento: a conexão não fica muda enquanto o modelo pensa.
BATIMENTO_SEGUNDOS = 15.0
ID_DO_RUN = re.compile(r"[A-Za-z0-9_-]{1,64}")
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def _recusa(status: int, codigo: str) -> JSONResponse:
    return JSONResponse({"error": codigo}, status_code=status)


async def _validar(
    request: Request, settings: Settings
) -> tuple[RunAgentInput, Contexto] | JSONResponse:
    if request.headers.get("content-type", "").split(";")[0].strip() != "application/json":
        return _recusa(415, "so_json")
    token = settings.AGENTS_TOKEN_INTERNO
    recebido = request.headers.get("x-token-interno", "")
    if token and not hmac.compare_digest(recebido, token.get_secret_value()):
        return _recusa(401, "nao_autorizado")
    try:
        entrada = RunAgentInput.model_validate(await request.json())
        contexto = Contexto.model_validate(entrada.forwarded_props or {})
    except (ValueError, ValidationError, RecursionError):
        # Sem o detalhe: o erro do Pydantic cita o valor recebido, que pode ser texto do chat.
        return _recusa(400, "entrada_invalida")
    if not (UUID.fullmatch(entrada.thread_id) and ID_DO_RUN.fullmatch(entrada.run_id)):
        return _recusa(400, "entrada_invalida")
    return entrada, contexto


def criar_rota(settings: Settings, fabricar: FabricaDeExecutor, filtrar: Filtro) -> APIRouter:
    router = APIRouter()
    encoder = EventEncoder()

    @router.post("/agentes/futebol")
    async def rodar(request: Request) -> Response:
        structlog.contextvars.clear_contextvars()
        validado = await _validar(request, settings)
        if isinstance(validado, JSONResponse):
            return validado
        entrada, contexto = validado
        structlog.contextvars.bind_contextvars(thread_id=entrada.thread_id, run_id=entrada.run_id)
        # Antes das ferramentas: a recusa não consulta o MCP nem o agente. Sem pergunta no fim da
        # conversa, quem recusa é o agente (400), sem gastar o classificador.
        pergunta, anterior = pergunta_e_anterior(entrada)
        bloqueio = await filtrar(pergunta, anterior) if pergunta else None
        try:
            if bloqueio:
                # Só a categoria: o texto da pergunta não vai para o log.
                logger.info("pergunta bloqueada", categoria=bloqueio)
                eventos = recusar(entrada, bloqueio)
            else:
                gerar = await fabricar()
                eventos = gerar(entrada, contexto)
            primeiro = await anext(eventos)
        except EntradaInvalida:
            return _recusa(400, "entrada_invalida")
        except Exception as erro:
            # O MCP fora do ar (as ferramentas são listadas a cada run): nada a fazer sem os dados.
            logger.warning("run recusado: ferramentas indisponíveis", erro=type(erro).__name__)
            return _recusa(503, "ferramentas_indisponiveis")
        logger.info("run iniciado", mensagens=len(entrada.messages))
        return StreamingResponse(
            _com_batimento(primeiro, eventos, entrada, encoder),
            media_type=encoder.get_content_type(),
            headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
        )

    return router


async def _com_batimento(
    primeiro: BaseEvent,
    eventos: AsyncGenerator[BaseEvent],
    entrada: RunAgentInput,
    encoder: EventEncoder,
) -> AsyncIterator[str]:
    """Repassa os eventos com o batimento e o teto do run. O run roda numa tarefa própria: quando a
    conexão cai, a tarefa é cancelada, e a chamada ao modelo para junto."""
    yield encoder.encode(primeiro)
    fila: asyncio.Queue[BaseEvent | None] = asyncio.Queue(maxsize=1)

    async def produzir() -> None:
        # Fechar o gerador também na queda da conexão: a chamada ao modelo para junto.
        async with contextlib.aclosing(eventos):
            try:
                async for evento in eventos:
                    await fila.put(evento)
            except Exception as erro:
                # O executor já fecha os erros num RUN_ERROR; este é o último recurso.
                logger.warning("run quebrou fora do executor", erro=type(erro).__name__)
                await fila.put(
                    RunErrorEvent(message=mensagem_de_erro("erro_do_agente"), code="erro_do_agente")
                )
        await fila.put(None)

    tarefa = asyncio.create_task(produzir())
    limite = time.monotonic() + TETO_DO_RUN_SEGUNDOS
    try:
        while True:
            restante = limite - time.monotonic()
            if restante <= 0:
                logger.warning("run cortado pelo teto", teto_s=TETO_DO_RUN_SEGUNDOS)
                yield encoder.encode(
                    RunErrorEvent(message=mensagem_de_erro("tempo_esgotado"), code="tempo_esgotado")
                )
                return
            try:
                evento = await asyncio.wait_for(fila.get(), min(BATIMENTO_SEGUNDOS, restante))
            except TimeoutError:
                yield ": ping\n\n"
                continue
            if evento is None:
                return
            yield encoder.encode(evento)
    finally:
        tarefa.cancel()
        await asyncio.gather(tarefa, return_exceptions=True)
