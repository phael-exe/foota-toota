from pathlib import Path

import pytest

from soccer_hub_agents.agent.fabrica import _sem_token, _token_do_mcp
from soccer_hub_agents.id_token import IdToken
from soccer_hub_agents.settings import InvalidSettingsError, Settings, parse_settings

ENV_DIR = Path(__file__).resolve().parents[3] / "env"
MINIMO = {"AGENTS_MCP_URL": "http://127.0.0.1:8002/mcp", "ANTHROPIC_API_KEY": "chave"}


def _arquivo(nome: str) -> dict[str, str]:
    linhas = (ENV_DIR / f"{nome}.env").read_text(encoding="utf-8").splitlines()
    pares = (linha.split("=", 1) for linha in linhas if "=" in linha and not linha.startswith("#"))
    return {chave.strip(): valor.strip() for chave, valor in pares}


@pytest.mark.parametrize("nome", ["local", "qa", "prod"])
def test_os_env_versionados_listam_todas_as_variaveis(nome: str) -> None:
    assert set(Settings.model_fields) - set(_arquivo(nome)) == set()


def test_o_local_vale_com_a_chave_do_env_pessoal() -> None:
    settings = parse_settings({**_arquivo("local"), "ANTHROPIC_API_KEY": "chave"})
    assert settings.AGENTS_MODEL == "claude-haiku-5-5"
    assert settings.AGENTS_LLM_URL is None


def test_sem_chave_e_sem_llm_falso_nao_sobe() -> None:
    with pytest.raises(InvalidSettingsError, match="ANTHROPIC_API_KEY"):
        parse_settings({"AGENTS_MCP_URL": MINIMO["AGENTS_MCP_URL"]})


def test_so_com_a_chave_da_openai_ela_atende_sozinha() -> None:
    settings = parse_settings(
        {"AGENTS_MCP_URL": MINIMO["AGENTS_MCP_URL"], "OPENAI_API_KEY": "chave"}
    )
    assert settings.ANTHROPIC_API_KEY is None
    assert settings.AGENTS_FALLBACK_MODEL == "gpt-6-luna"


def test_a_openai_falsa_e_recusada_em_prod() -> None:
    with pytest.raises(InvalidSettingsError, match="AGENTS_FALLBACK_LLM_URL"):
        parse_settings({**MINIMO, "APP_ENV": "prod", "AGENTS_FALLBACK_LLM_URL": "http://llm"})


def test_o_llm_falso_dispensa_a_chave_fora_de_prod() -> None:
    settings = parse_settings(
        {"AGENTS_MCP_URL": MINIMO["AGENTS_MCP_URL"], "AGENTS_LLM_URL": "http://127.0.0.1:8001"}
    )
    assert settings.ANTHROPIC_API_KEY is None


def test_o_llm_falso_e_recusado_em_prod() -> None:
    with pytest.raises(InvalidSettingsError, match="não roda em prod"):
        parse_settings({**MINIMO, "APP_ENV": "prod", "AGENTS_LLM_URL": "http://llm"})


@pytest.mark.parametrize(
    "nome", ["LANGSMITH_TRACING", "LANGCHAIN_API_KEY", "LC_OUTPUT_VERSION", "SSLKEYLOGFILE"]
)
def test_variaveis_que_mudam_o_langchain_sao_recusadas(nome: str) -> None:
    with pytest.raises(InvalidSettingsError, match=nome):
        parse_settings({**MINIMO, nome: "true"})


def test_modelo_fora_da_lista_e_recusado() -> None:
    with pytest.raises(InvalidSettingsError, match="AGENTS_MODEL"):
        parse_settings({**MINIMO, "AGENTS_MODEL": "claude-opus-5-5"})


def test_no_cloud_run_o_mcp_e_chamado_com_o_id_token_da_origem_dele() -> None:
    local = parse_settings(MINIMO)
    assert _token_do_mcp(local) is _sem_token
    prod = parse_settings(
        {**MINIMO, "APP_ENV": "prod", "AGENTS_MCP_URL": "https://mcp-123.a.run.app/mcp"}
    )
    token = _token_do_mcp(prod)
    assert isinstance(token, IdToken)
    assert token._publico == "https://mcp-123.a.run.app"  # pyright: ignore[reportAttributeAccessIssue]
