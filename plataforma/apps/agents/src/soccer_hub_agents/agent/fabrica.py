"""Monta o executor de cada run: os modelos e as ferramentas do MCP (listadas a cada run)."""

from collections.abc import AsyncGenerator, Awaitable, Callable
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from ag_ui.core import BaseEvent, RunAgentInput
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool

from soccer_hub_agents.agent.execucao import executar, para_langchain
from soccer_hub_agents.agent.ferramentas import Token, carregar_ferramentas
from soccer_hub_agents.agent.llm import criar_modelos
from soccer_hub_agents.contrato import Contexto, Executor, FabricaDeExecutor
from soccer_hub_agents.id_token import IdToken
from soccer_hub_agents.settings import Settings

BRASILIA = ZoneInfo("America/Sao_Paulo")

Carregador = Callable[[], Awaitable[list[BaseTool]]]


async def _sem_token() -> str | None:
    return None


def _token_do_mcp(settings: Settings) -> Token:
    """Em local, o MCP não confere quem chama; no Cloud Run, ele é privado e pede o ID token."""
    if settings.APP_ENV == "local":
        return _sem_token
    url = settings.AGENTS_MCP_URL
    return IdToken(f"{url.scheme}://{url.host}")


def criar_fabrica(
    settings: Settings,
    *,
    modelo: BaseChatModel | None = None,
    reservas: list[BaseChatModel] | None = None,
    carregar: Carregador | None = None,
    token_do_mcp: Token | None = None,
) -> FabricaDeExecutor:
    """`modelo`, `reservas` e `carregar` são para os testes trocarem o LLM e o MCP."""
    if modelo:
        modelo_do_run, reservas_do_run = modelo, reservas or []
    else:
        modelo_do_run, reservas_do_run = criar_modelos(settings)
    url_do_mcp = str(settings.AGENTS_MCP_URL)
    token = token_do_mcp or _token_do_mcp(settings)

    async def carregar_do_mcp() -> list[BaseTool]:
        return await carregar_ferramentas(url_do_mcp, token)

    carregador = carregar or carregar_do_mcp

    async def fabricar() -> Executor:
        ferramentas = await carregador()

        def gerar(entrada: RunAgentInput, contexto: Contexto) -> AsyncGenerator[BaseEvent]:
            agora = (contexto.agora or datetime.now(UTC)).astimezone(BRASILIA)
            time = contexto.usuario.time_do_coracao
            mensagens = para_langchain(
                entrada,
                nome=contexto.usuario.nome,
                time=time.nome_curto if time else None,
                agora=agora,
            )
            return executar(
                entrada,
                mensagens,
                modelo=modelo_do_run,
                reservas=reservas_do_run,
                ferramentas=ferramentas,
            )

        return gerar

    return fabricar
