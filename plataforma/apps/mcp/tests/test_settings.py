from pathlib import Path

import pytest

from soccer_hub_mcp.settings import InvalidSettingsError, Settings, parse_settings

ENV_DIR = Path(__file__).resolve().parents[3] / "env"


def _arquivo(nome: str) -> dict[str, str]:
    linhas = (ENV_DIR / f"{nome}.env").read_text(encoding="utf-8").splitlines()
    pares = (linha.split("=", 1) for linha in linhas if "=" in linha and not linha.startswith("#"))
    return {chave.strip(): valor.strip() for chave, valor in pares}


@pytest.mark.parametrize("nome", ["local", "qa", "prod"])
def test_os_env_versionados_listam_todas_as_variaveis(nome: str) -> None:
    assert set(Settings.model_fields) - set(_arquivo(nome)) == set()


def test_o_local_e_valido() -> None:
    assert str(parse_settings(_arquivo("local")).MCP_API_URL) == "http://127.0.0.1:8000/"


@pytest.mark.parametrize("url", ["", "http://api/api/futebol", "ftp://api"])
def test_a_url_da_api_e_so_a_origem(url: str) -> None:
    with pytest.raises(InvalidSettingsError, match="MCP_API_URL"):
        parse_settings({"MCP_API_URL": url})
