"""Um run do agente, em eventos do AG-UI: o que a API repassa ao navegador.

O agente é o `create_agent` do LangChain, com o teto de chamadas ao modelo e o cache de prompt da
Anthropic. Sem checkpointer: a conversa chega inteira a cada run (ADR 0011).
"""

import json
import time
import uuid
from collections.abc import AsyncGenerator
from datetime import datetime
from typing import Any

import anthropic
import openai
import structlog
from ag_ui.core import (
    AssistantMessage,
    BaseEvent,
    RunAgentInput,
    RunErrorEvent,
    RunFinishedEvent,
    RunStartedEvent,
    TextMessageContentEvent,
    TextMessageEndEvent,
    TextMessageStartEvent,
    ToolCallArgsEvent,
    ToolCallEndEvent,
    ToolCallResultEvent,
    ToolCallStartEvent,
    UserMessage,
)
from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware, ModelFallbackMiddleware
from langchain_anthropic.middleware import AnthropicPromptCachingMiddleware
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.tools import BaseTool
from langgraph.errors import GraphBubbleUp

from soccer_hub_agents.agent.prompt import SISTEMA, com_contexto
from soccer_hub_agents.agent.tela import resultado_para_a_tela
from soccer_hub_agents.contrato import EntradaInvalida, mensagem_de_erro
from soccer_hub_agents.guardrails import TAMANHO_MAXIMO

logger = structlog.get_logger("soccer_hub_agents")

MAX_CHAMADAS_AO_MODELO = 8
# A conversa da aba vai inteira, mas o agente lê só as últimas trocas, e só o texto delas.
JANELA_DE_MENSAGENS = 10
# O mesmo limite do filtro (guardrails.py), que recusa o que passa dele; aqui só corta o histórico.
TAMANHO_MAXIMO_DA_MENSAGEM = TAMANHO_MAXIMO
SEM_RESPOSTA = "Não consegui responder a essa pergunta. Tente perguntar de outro jeito."


def para_langchain(
    entrada: RunAgentInput, *, nome: str | None, time: str | None, agora: datetime
) -> list[BaseMessage]:
    """As últimas trocas da conversa, só com o texto, e o contexto na frente da última pergunta."""
    textos: list[BaseMessage] = []
    for mensagem in entrada.messages[-JANELA_DE_MENSAGENS:]:
        conteudo = mensagem.content if isinstance(mensagem.content, str) else None
        if not conteudo or not conteudo.strip():
            continue
        conteudo = conteudo[:TAMANHO_MAXIMO_DA_MENSAGEM]
        if isinstance(mensagem, UserMessage):
            textos.append(HumanMessage(conteudo))
        elif isinstance(mensagem, AssistantMessage):
            textos.append(AIMessage(conteudo))
    if not textos or not isinstance(textos[-1], HumanMessage):
        raise EntradaInvalida("a conversa precisa terminar numa pergunta")
    ultima = textos[-1]
    textos[-1] = HumanMessage(com_contexto(str(ultima.content), nome=nome, time=time, agora=agora))
    return textos


def _codigo_do_erro(erro: BaseException) -> str:
    """Só um código estável: a mensagem de uma exceção pode carregar texto do chat."""
    if isinstance(erro, anthropic.APITimeoutError | openai.APITimeoutError):
        return "llm_timeout"
    if isinstance(erro, anthropic.RateLimitError | openai.RateLimitError):
        return "llm_ocupado"
    if isinstance(erro, anthropic.APIError | openai.APIError):
        return "llm_indisponivel"
    return "erro_do_agente"


def _nome_do_modelo(modelo: object) -> str | None:
    """O nome do modelo: `model` no ChatAnthropic, `model_name` no ChatOpenAI."""
    return getattr(modelo, "model", None) or getattr(modelo, "model_name", None)


class _ReservaComRegistro(ModelFallbackMiddleware):
    """A troca para a reserva quando o modelo falha, deixando no log cada tentativa que falhou.

    Vem depois do cache de prompt: ele marca o pedido para o Claude, e a troca tira a marca antes
    de mandar o pedido à OpenAI.
    """

    async def awrap_model_call(self, request, handler):  # pyright: ignore[reportIncompatibleMethodOverride]
        async def com_registro(pedido):
            try:
                return await handler(pedido)
            except GraphBubbleUp:
                raise
            except Exception as erro:
                # O tipo e o código vão para o log; a mensagem não, porque pode trazer o chat.
                logger.warning(
                    "modelo falhou",
                    modelo=_nome_do_modelo(pedido.model),
                    codigo=_codigo_do_erro(erro),
                    erro=type(erro).__name__,
                )
                raise

        return await super().awrap_model_call(request, com_registro)


class _Tradutor:
    """Os eventos do LangGraph em eventos do AG-UI, guardando o que o log do fim do run precisa."""

    def __init__(self) -> None:
        self.mensagem_id: str | None = None
        self.escreveu = False
        self.usos: list[dict] = []
        # Quem respondeu cada chamada: com a reserva em ação, nem sempre é o modelo principal.
        self.modelos: list[str] = []
        self.chamadas_de_ferramenta = 0

    def texto(self, delta: str) -> list[BaseEvent]:
        if not delta:
            return []
        eventos: list[BaseEvent] = []
        if self.mensagem_id is None:
            self.mensagem_id = str(uuid.uuid4())
            eventos.append(TextMessageStartEvent(message_id=self.mensagem_id, role="assistant"))
        eventos.append(TextMessageContentEvent(message_id=self.mensagem_id, delta=delta))
        self.escreveu = True
        return eventos

    def fechar_texto(self) -> list[BaseEvent]:
        if self.mensagem_id is None:
            return []
        evento = TextMessageEndEvent(message_id=self.mensagem_id)
        self.mensagem_id = None
        return [evento]

    def ferramenta(self, chamada_id: str, nome: str, argumentos: object) -> list[BaseEvent]:
        # O texto antes da ferramenta fecha; o que vier depois é outra mensagem.
        delta = json.dumps(argumentos or {}, ensure_ascii=False, default=str)
        return [
            *self.fechar_texto(),
            ToolCallStartEvent(tool_call_id=chamada_id, tool_call_name=nome),
            ToolCallArgsEvent(tool_call_id=chamada_id, delta=delta),
            ToolCallEndEvent(tool_call_id=chamada_id),
        ]

    def resultado(self, chamada_id: str, ferramenta: str, saida: object) -> list[BaseEvent]:
        self.chamadas_de_ferramenta += 1
        # A tela só mostra que a consulta terminou; o dado fica com o agente. A exceção é o
        # vídeo, que o cartão do chat precisa (agent/tela.py valida o que vai).
        conteudo = resultado_para_a_tela(ferramenta, saida)
        mensagem_id = str(uuid.uuid4())
        return [
            ToolCallResultEvent(message_id=mensagem_id, tool_call_id=chamada_id, content=conteudo)
        ]

    def traduzir(self, evento: dict) -> list[BaseEvent]:
        tipo = evento["event"]
        if tipo == "on_chat_model_stream":
            return self.texto(evento["data"]["chunk"].text)
        if tipo == "on_tool_start":
            return self.ferramenta(evento["run_id"], evento["name"], evento["data"].get("input"))
        if tipo == "on_tool_end":
            return self.resultado(evento["run_id"], evento["name"], evento["data"].get("output"))
        if tipo == "on_chat_model_end":
            self.usos.append(evento["data"]["output"].usage_metadata or {})
            nome = evento.get("metadata", {}).get("ls_model_name")
            if nome:
                self.modelos.append(nome)
        return []

    def fim(self) -> list[BaseEvent]:
        # Recusa do modelo, teto de chamadas ou resposta vazia: a tela nunca fica sem nada.
        eventos = [] if self.escreveu else self.texto(SEM_RESPOSTA)
        return [*eventos, *self.fechar_texto()]


async def executar(
    entrada: RunAgentInput,
    mensagens: list[BaseMessage],
    *,
    modelo: BaseChatModel,
    reservas: list[BaseChatModel] | None = None,
    ferramentas: list[BaseTool],
) -> AsyncGenerator[BaseEvent]:
    # Os genéricos do create_agent não fecham com as classes de middleware da própria biblioteca.
    middleware: list[Any] = [
        ModelCallLimitMiddleware(run_limit=MAX_CHAMADAS_AO_MODELO, exit_behavior="end"),
        # Sem o Claude como principal, não há o que marcar: segue sem cache e sem aviso.
        AnthropicPromptCachingMiddleware(ttl="5m", unsupported_model_behavior="ignore"),
    ]
    if reservas:
        # Por último: a troca precisa vir depois do cache, que marca o pedido só para o Claude.
        middleware.append(_ReservaComRegistro(*reservas))
    agente = create_agent(modelo, ferramentas, system_prompt=SISTEMA, middleware=middleware)
    inicio = time.monotonic()
    tradutor = _Tradutor()
    desfecho = "cancelado"

    yield RunStartedEvent(thread_id=entrada.thread_id, run_id=entrada.run_id)
    try:
        estado: Any = {"messages": mensagens}
        async for evento in agente.astream_events(estado, version="v2"):
            for traduzido in tradutor.traduzir(evento):  # pyright: ignore[reportArgumentType]
                yield traduzido
        for traduzido in tradutor.fim():
            yield traduzido
        desfecho = "concluido"
        yield RunFinishedEvent(thread_id=entrada.thread_id, run_id=entrada.run_id)
    except Exception as erro:
        codigo = _codigo_do_erro(erro)
        desfecho = codigo
        # O tipo vai para o log; a mensagem não, porque pode trazer o texto do chat.
        logger.warning("run falhou", codigo=codigo, erro=type(erro).__name__)
        for traduzido in tradutor.fechar_texto():
            yield traduzido
        yield RunErrorEvent(message=mensagem_de_erro(codigo), code=codigo)
    finally:
        usos = tradutor.usos
        detalhes = [u.get("input_token_details") or {} for u in usos]
        principal = _nome_do_modelo(modelo)
        logger.info(
            "run encerrado",
            desfecho=desfecho,
            duration_ms=round((time.monotonic() - inicio) * 1000),
            modelo=tradutor.modelos[-1] if tradutor.modelos else principal,
            reserva_usada=any(nome != principal for nome in tradutor.modelos),
            chamadas_ao_modelo=len(usos),
            chamadas_de_ferramenta=tradutor.chamadas_de_ferramenta,
            input_tokens=sum(u.get("input_tokens", 0) for u in usos),
            output_tokens=sum(u.get("output_tokens", 0) for u in usos),
            cache_lido_tokens=sum(d.get("cache_read", 0) for d in detalhes),
            cache_criado_tokens=sum(d.get("cache_creation", 0) for d in detalhes),
        )
