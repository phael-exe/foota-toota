"""O chat (ADR 0011): a API confere quem pergunta e repassa o run aos agentes, em SSE.

O navegador fala o AG-UI, e o stream fica fora do cliente gerado. A API decide o que vai aos
agentes: só o texto das últimas trocas, o primeiro nome, o time do coração e o "agora" da
plataforma.
"""

import asyncio
import json
import time
import uuid
from collections.abc import AsyncGenerator, Awaitable, Callable
from datetime import date, datetime
from http import HTTPStatus
from typing import Annotated, Any
from zoneinfo import ZoneInfo

import httpx2
import structlog
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from soccer_hub_api.auth import CurrentUser, exigir_a_mesma_origem
from soccer_hub_api.conversas import (
    ID_DO_VIDEO,
    TAMANHO_MAXIMO_DO_TEXTO,
    MensagemGuardada,
    VideoGuardado,
    registrar_troca,
)
from soccer_hub_api.id_token import IdToken
from soccer_hub_api.models import User
from soccer_hub_api.paths import API_PREFIX
from soccer_hub_api.settings import Settings

logger = structlog.get_logger("soccer_hub_api.chat")

# Os tempos diminuem de fora para dentro: o proxy do web dá 120 s, a API 90 s, os agentes 75 s.
TETO_SEGUNDOS = 90.0
# Os agentes mandam um `: ping` a cada 15 s: três sem nada é um agente mudo.
SILENCIO_SEGUNDOS = 45.0
# O que vai aos agentes: as últimas trocas, só o texto.
JANELA = 10
TAMANHO_MAXIMO = 2000
TERMINAIS = frozenset({"RUN_FINISHED", "RUN_ERROR"})
# Gravar a conversa não pode segurar o fim da resposta: banco lento vira conversa não gravada.
TEMPO_PARA_GRAVAR_SEGUNDOS = 5.0
BRASILIA = ZoneInfo("America/Sao_Paulo")
SEM_CACHE = {"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"}

router = APIRouter(prefix=f"{API_PREFIX}/chat", dependencies=[Depends(exigir_a_mesma_origem)])


class _Mensagem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: Annotated[str, Field(min_length=1, max_length=100)]
    role: str
    content: str | list[dict[str, Any]] | None = None

    def texto(self) -> str:
        if isinstance(self.content, list):
            return " ".join(str(p.get("text", "")) for p in self.content if p.get("type") == "text")
        return self.content or ""


class _Pedido(BaseModel):
    """O run que o `@ag-ui/client` manda. As ferramentas e o contexto do navegador são ignorados."""

    model_config = ConfigDict(extra="ignore")

    thread_id: uuid.UUID = Field(alias="threadId")
    run_id: Annotated[str, Field(alias="runId", pattern=r"^[A-Za-z0-9_-]{1,64}$")]
    messages: Annotated[list[_Mensagem], Field(max_length=200)]


class _Recusa(Exception):
    def __init__(self, status: int, codigo: str) -> None:
        self.status, self.codigo = status, codigo


def liberado(settings: Settings, user: User) -> bool:
    """Fechado por padrão: a lista vazia não libera ninguém."""
    return user.email.strip().lower() in settings.emails_do_chat


class CotaDoDia:
    """As perguntas de cada pessoa no dia de Brasília, na memória da instância."""

    def __init__(self, limite: int, hoje: Callable[[], date] | None = None) -> None:
        self.limite = limite
        self._hoje = hoje or (lambda: datetime.now(BRASILIA).date())
        self._dia: date | None = None
        self._contagem: dict[uuid.UUID, int] = {}

    def consumir(self, user_id: uuid.UUID) -> bool:
        if not self.limite:
            return True
        hoje = self._hoje()
        if hoje != self._dia:
            self._dia, self._contagem = hoje, {}
        if self._contagem.get(user_id, 0) >= self.limite:
            return False
        self._contagem[user_id] = self._contagem.get(user_id, 0) + 1
        return True


class ClienteDosAgentes:
    """O HTTP até os agentes, sem proxy nem redirect do ambiente. Em local, a API manda o token
    interno; no Cloud Run, o ID token da conta dela (o serviço dos agentes é privado)."""

    def __init__(
        self,
        settings: Settings,
        transporte: httpx2.AsyncBaseTransport | None = None,
        id_token: Callable[[], Awaitable[str]] | None = None,
    ) -> None:
        url = str(settings.CHAT_AGENTES_URL).rstrip("/")
        token = settings.AGENTS_TOKEN_INTERNO
        self._interno = token.get_secret_value() if token else None
        self._id_token = None if settings.APP_ENV == "local" else (id_token or IdToken(url))
        self._http = httpx2.AsyncClient(
            base_url=url,
            transport=transporte,
            trust_env=False,
            follow_redirects=False,
            # O `read` é o silêncio máximo entre dois pedaços do stream.
            timeout=httpx2.Timeout(10.0, read=SILENCIO_SEGUNDOS),
        )

    async def _cabecalhos(self) -> dict[str, str]:
        if self._id_token:
            return {"Authorization": f"Bearer {await self._id_token()}"}
        return {"x-token-interno": self._interno} if self._interno else {}

    async def abrir(self, corpo: dict[str, Any]) -> httpx2.Response:
        pedido = self._http.build_request(
            "POST", "/agentes/futebol", json=corpo, headers=await self._cabecalhos()
        )
        return await self._http.send(pedido, stream=True)

    async def fechar(self) -> None:
        await self._http.aclose()


def _primeiro_nome(user: User) -> str | None:
    # Só o primeiro nome vai ao modelo: o suficiente para tratar a pessoa pelo nome.
    partes = (user.name or "").split()
    return partes[0][:40] if partes and "@" not in partes[0] else None


async def _montar(request: Request, user: User, pedido: _Pedido) -> dict[str, Any]:
    mensagens = [
        {"id": m.id, "role": m.role, "content": m.texto()}
        for m in pedido.messages
        if m.role in ("user", "assistant") and m.texto().strip()
    ][-JANELA:]
    if not mensagens or mensagens[-1]["role"] != "user":
        raise _Recusa(400, "entrada_invalida")
    if len(mensagens[-1]["content"]) > TAMANHO_MAXIMO:
        raise _Recusa(400, "pergunta_longa")
    for m in mensagens:
        m["content"] = m["content"][:TAMANHO_MAXIMO]

    futebol = request.app.state.futebol.atual()
    time_do_coracao = None
    if user.time_do_coracao:
        detalhe = await futebol.time(user.time_do_coracao)
        time_do_coracao = {"nome_curto": detalhe.time.nome_curto} if detalhe else None
    versao = await futebol.versao()
    return {
        "threadId": str(pedido.thread_id),
        "runId": pedido.run_id,
        "state": None,
        "messages": mensagens,
        "tools": [],
        "context": [],
        "forwardedProps": {
            "usuario": {"nome": _primeiro_nome(user), "time_do_coracao": time_do_coracao},
            "agora": versao.agora.isoformat(),
        },
    }


# O `message` do RUN_ERROR é o que a tela mostra; o `code` fica estável para o log e os testes.
MENSAGENS_DE_ERRO = {
    "tempo_esgotado": "A resposta passou do tempo. Tente uma pergunta mais direta.",
}
FALHA = "Não consegui responder agora. Tente de novo em instantes."


def _erro(codigo: str) -> str:
    # A linha em branco na frente fecha um evento que o agente tenha deixado pela metade.
    evento = {"type": "RUN_ERROR", "message": MENSAGENS_DE_ERRO.get(codigo, FALHA), "code": codigo}
    return f"\ndata: {json.dumps(evento)}\n\n"


def _evento(linha: str) -> dict[str, Any] | None:
    try:
        evento = json.loads(linha.removeprefix("data: "))
    except ValueError:
        return None
    return evento if isinstance(evento, dict) else None


def _video_do_resultado(conteudo: Any) -> VideoGuardado | None:
    """O vídeo que a busca mandou à tela (ADR 0014), se o resultado for esse e o id valer."""
    try:
        bruto = json.loads(conteudo)["video"]
        if not (isinstance(bruto, dict) and ID_DO_VIDEO.fullmatch(bruto["video_id"])):
            return None
        return VideoGuardado(
            video_id=bruto["video_id"], titulo=bruto["titulo"], canal=bruto["canal"]
        )
    except (TypeError, ValueError, KeyError):
        return None


class _Captura:
    """A resposta do assistente, montada dos mesmos eventos que a API repassa ao navegador.

    O texto vem dos `TEXT_MESSAGE_CONTENT` (um trecho antes da ferramenta e outro depois viram dois
    parágrafos) e o vídeo, do resultado da busca de vídeo. O resultado das outras ferramentas é só
    "concluída" ou "falhou": não há o que guardar.
    """

    def __init__(self) -> None:
        self._ordem: list[str] = []
        self._trechos: dict[str, list[str]] = {}
        self._atual: str | None = None
        self._video: VideoGuardado | None = None

    def ver(self, evento: dict[str, Any]) -> None:
        tipo = evento.get("type")
        mensagem_id = evento.get("messageId")
        if tipo == "TEXT_MESSAGE_START" and isinstance(mensagem_id, str):
            self._atual = mensagem_id
            self._ordem.append(mensagem_id)
            self._trechos[mensagem_id] = []
        elif (
            tipo == "TEXT_MESSAGE_CONTENT" and self._atual and isinstance(evento.get("delta"), str)
        ):
            self._trechos[self._atual].append(evento["delta"])
        elif tipo == "TOOL_CALL_RESULT":
            self._video = _video_do_resultado(evento.get("content")) or self._video

    def resposta(self) -> MensagemGuardada | None:
        """A mensagem do assistente, ou `None` se a resposta não teve texto nem vídeo."""
        textos = ["".join(self._trechos[i]).strip() for i in self._ordem]
        texto = "\n\n".join(t for t in textos if t)[:TAMANHO_MAXIMO_DO_TEXTO]
        if not texto and self._video is None:
            return None
        return MensagemGuardada(
            id=self._ordem[0] if self._ordem else str(uuid.uuid4()),
            role="assistant",
            texto=texto,
            video=self._video,
        )


class _Registro:
    """O que grava a troca desta pergunta: a conversa da aba, de quem perguntou."""

    def __init__(
        self,
        sessionmaker: Any,
        user_id: uuid.UUID,
        thread_id: uuid.UUID,
        pergunta: MensagemGuardada,
    ) -> None:
        self._args = (sessionmaker, user_id, thread_id, pergunta)

    async def gravar(self, captura: _Captura) -> None:
        try:
            # Montar a resposta também fica aqui dentro: um evento fora do formato (um messageId
            # vazio) não pode derrubar o stream antes do RUN_FINISHED.
            resposta = captura.resposta()
            if resposta is None:
                return
            await asyncio.wait_for(
                registrar_troca(*self._args, resposta), TEMPO_PARA_GRAVAR_SEGUNDOS
            )
        except Exception as erro:
            # Só o tipo: a mensagem de um erro de banco pode trazer o texto da conversa.
            logger.warning("conversa não gravada", erro=type(erro).__name__)


async def _repassar(
    resposta: httpx2.Response, user_id: uuid.UUID, registro: _Registro | None = None
) -> AsyncGenerator[str]:
    """Os eventos dos agentes, tal como vieram, com um evento final garantido e o teto do chat."""
    inicio = time.monotonic()
    desfecho = "cancelado"
    terminou = False
    captura = _Captura()
    linhas = resposta.aiter_lines()
    try:
        while True:
            restante = TETO_SEGUNDOS - (time.monotonic() - inicio)
            if restante <= 0:
                raise TimeoutError
            try:
                linha = await asyncio.wait_for(anext(linhas), restante)
            except StopAsyncIteration:
                break
            if linha.startswith("data: ") and (evento := _evento(linha)):
                captura.ver(evento)
                tipo, codigo = evento.get("type"), evento.get("code")
                if tipo in TERMINAIS:
                    terminou = True
                    desfecho = "concluido" if tipo == "RUN_FINISHED" else (codigo or "erro")
                    if tipo == "RUN_FINISHED" and registro:
                        # Antes de repassar o fim: ao recarregar a lista, a troca já está lá.
                        await registro.gravar(captura)
            yield linha + "\n"
        if not terminou:
            desfecho = "agente_interrompido"
            yield _erro(desfecho)
    except TimeoutError:
        desfecho = "tempo_esgotado"
        yield _erro(desfecho)
    except httpx2.ReadTimeout:
        desfecho = "agente_mudo"
        yield _erro(desfecho)
    except httpx2.HTTPError:
        desfecho = "agente_interrompido"
        yield _erro(desfecho)
    finally:
        # Fechar a resposta derruba a conexão com os agentes, que cancelam o run e o modelo.
        await resposta.aclose()
        logger.info(
            "chat",
            user_id=str(user_id),
            desfecho=desfecho,
            duration_ms=round((time.monotonic() - inicio) * 1000),
        )


async def _preparar(request: Request, user: User) -> dict[str, Any]:
    """O run que vai aos agentes, ou a recusa: a lista do chat, a entrada e a cota."""
    settings: Settings = request.app.state.settings
    if not liberado(settings, user):
        logger.info("chat negado", user_id=str(user.id))
        raise _Recusa(403, "chat_nao_liberado")
    try:
        pedido = _Pedido.model_validate(await request.json())
    except (ValueError, ValidationError, RecursionError):
        # Sem o detalhe: o erro do Pydantic cita o valor recebido, que é texto do chat.
        raise _Recusa(400, "entrada_invalida") from None
    corpo = await _montar(request, user, pedido)
    if not request.app.state.cota_do_chat.consumir(user.id):
        raise _Recusa(429, "cota_do_dia")
    return corpo


async def _abrir(agentes: ClienteDosAgentes | None, corpo: dict[str, Any]) -> httpx2.Response:
    if agentes is None:
        raise _Recusa(503, "chat_indisponivel")
    try:
        resposta = await agentes.abrir(corpo)
    except httpx2.HTTPError as erro:
        logger.warning("agentes fora do ar", erro=type(erro).__name__)
        raise _Recusa(503, "chat_indisponivel") from None
    if resposta.status_code != HTTPStatus.OK:
        await resposta.aclose()
        logger.warning("agentes recusaram o run", status=resposta.status_code)
        raise _Recusa(503, "chat_indisponivel")
    return resposta


@router.post("", include_in_schema=False)
async def chat(request: Request, user: CurrentUser) -> Response:
    """Uma pergunta ao chat: o run do AG-UI, respondido em SSE."""
    try:
        corpo = await _preparar(request, user)
        resposta = await _abrir(request.app.state.agentes, corpo)
    except _Recusa as recusa:
        return JSONResponse({"error": recusa.codigo}, status_code=recusa.status)
    ultima = corpo["messages"][-1]
    pergunta = MensagemGuardada(id=ultima["id"], role="user", texto=ultima["content"])
    registro = _Registro(
        request.app.state.sessionmaker, user.id, uuid.UUID(corpo["threadId"]), pergunta
    )
    return StreamingResponse(
        _repassar(resposta, user.id, registro),
        media_type="text/event-stream",
        headers=SEM_CACHE,
    )


def iniciar(settings: Settings, transporte: httpx2.AsyncBaseTransport | None = None) -> dict:
    """O estado do chat no app: o cliente dos agentes (se configurado) e a cota."""
    return {
        "agentes": ClienteDosAgentes(settings, transporte) if settings.CHAT_AGENTES_URL else None,
        "cota_do_chat": CotaDoDia(settings.CHAT_PERGUNTAS_POR_DIA),
    }
