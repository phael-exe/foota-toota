"""Quem é o modelo principal e quem fica de reserva, conforme as chaves (ADR 0012)."""

from anthropic.lib.vertex import AsyncAnthropicVertex
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI

from soccer_hub_agents.agent.filtro import _classificador
from soccer_hub_agents.agent.llm import ClaudeNoVertex, criar_modelos
from soccer_hub_agents.settings import parse_settings

BASE = {"AGENTS_MCP_URL": "http://127.0.0.1:8002/mcp"}


def test_so_com_o_claude_nao_ha_reserva() -> None:
    modelos = criar_modelos(parse_settings({**BASE, "ANTHROPIC_API_KEY": "a"}))
    assert isinstance(modelos.principal, ChatAnthropic)
    assert modelos.reservas == []
    assert modelos.principal.max_retries == 1


def test_com_as_duas_chaves_o_claude_vai_na_frente_e_a_openai_de_reserva() -> None:
    modelos = criar_modelos(
        parse_settings({**BASE, "ANTHROPIC_API_KEY": "a", "OPENAI_API_KEY": "o"})
    )
    assert isinstance(modelos.principal, ChatAnthropic)
    assert [type(m) for m in modelos.reservas] == [ChatOpenAI]
    # A reserva é a segunda tentativa: o Claude não repete antes de passar a vez.
    assert modelos.principal.max_retries == 0


def test_sem_a_chave_da_anthropic_a_openai_atende_sozinha() -> None:
    modelos = criar_modelos(parse_settings({**BASE, "OPENAI_API_KEY": "o"}))
    assert isinstance(modelos.principal, ChatOpenAI)
    assert modelos.reservas == []


def test_o_raciocinio_da_openai_depende_da_familia_do_modelo() -> None:
    chaves = {**BASE, "OPENAI_API_KEY": "o"}

    def principal(modelo: str) -> ChatOpenAI:
        settings = parse_settings({**chaves, "AGENTS_FALLBACK_MODEL": modelo})
        resultado = criar_modelos(settings).principal
        assert isinstance(resultado, ChatOpenAI)
        return resultado

    # Os gpt-6 recusam ferramentas com raciocínio na Chat Completions.
    assert principal("gpt-6-luna").reasoning_effort == "none"
    assert principal("gpt-5-mini").reasoning_effort == "low"
    assert principal("gpt-4.1").reasoning_effort is None


VERTEX = {**BASE, "AGENTS_LLM_PROVEDOR": "vertex", "AGENTS_VERTEX_PROJETO": "smart-soccer-hub"}


def test_pelo_vertex_o_agente_e_o_filtro_usam_o_cliente_do_vertex() -> None:
    settings = parse_settings({**VERTEX, "AGENTS_VERTEX_REGIAO": "us-east5"})
    principal = criar_modelos(settings).principal
    classificador = _classificador(settings)
    for modelo in (principal, classificador):
        # Continua um ChatAnthropic: o middleware do cache de prompt marca o pedido.
        assert isinstance(modelo, ClaudeNoVertex)
        assert isinstance(modelo, ChatAnthropic)
        cliente = modelo._async_client
        assert isinstance(cliente, AsyncAnthropicVertex)
        assert (cliente.project_id, cliente.region) == ("smart-soccer-hub", "us-east5")
        assert str(cliente.base_url) == "https://us-east5-aiplatform.googleapis.com/v1/"
        # Sem o LLM falso, o token vem das credenciais padrão do Google, na primeira chamada.
        assert cliente.access_token is None
    assert isinstance(classificador, ClaudeNoVertex)
    assert classificador.model == "claude-haiku-5-5"


def test_na_regiao_global_o_vertex_usa_o_endereco_global() -> None:
    principal = criar_modelos(parse_settings(VERTEX)).principal
    assert isinstance(principal, ClaudeNoVertex)
    assert str(principal._async_client.base_url) == "https://aiplatform.googleapis.com/v1/"


def test_o_sonnet_no_vertex_vai_sem_o_fallback_do_servidor() -> None:
    sonnet = {"AGENTS_MODEL": "claude-sonnet-5-5"}
    pela_api = criar_modelos(parse_settings({**BASE, **sonnet, "ANTHROPIC_API_KEY": "a"}))
    assert isinstance(pela_api.principal, ChatAnthropic)
    assert pela_api.principal.betas == ["server-side-fallback-2026-07-01"]
    pelo_vertex = criar_modelos(parse_settings({**VERTEX, **sonnet})).principal
    assert isinstance(pelo_vertex, ClaudeNoVertex)
    assert not pelo_vertex.betas
    assert "fallbacks" not in pelo_vertex.model_kwargs


def test_pelo_vertex_com_a_openai_ela_fica_de_reserva() -> None:
    modelos = criar_modelos(parse_settings({**VERTEX, "OPENAI_API_KEY": "o"}))
    assert isinstance(modelos.principal, ClaudeNoVertex)
    assert [type(m) for m in modelos.reservas] == [ChatOpenAI]
