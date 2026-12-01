"""Quem é o modelo principal e quem fica de reserva, conforme as chaves (ADR 0012)."""

from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI

from soccer_hub_agents.agent.llm import criar_modelos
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
