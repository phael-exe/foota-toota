"""As ligas vêm do bucket: o `ligas.toml` só completa a apresentação (nome, país e zonas)."""

from pathlib import Path

import pytest

from soccer_hub_api.futebol import normalizar as modulo
from soccer_hub_api.futebol.fonte import DadosCrus, ler, tabelas_de_fatores
from soccer_hub_api.futebol.normalizar import DadosFutebol, normalizar
from soccer_hub_domain.futebol import slug
from tests.futebol.conftest import AMOSTRA

SO_O_BRASILEIRAO = """
[brasileirao_serie_a]
nome = "Brasileirão Série A"
pais = "Brasil"
temporada = "ano"
zonas = [{ nome = "Rebaixamento", de = 17, ate = 20, tipo = "rebaixamento" }]
"""


@pytest.fixture(scope="module")
def crus() -> DadosCrus:
    return ler(str(AMOSTRA))


def com_o_toml(
    crus: DadosCrus, texto: str, pasta: Path, monkeypatch: pytest.MonkeyPatch
) -> DadosFutebol:
    toml = pasta / "ligas.toml"
    toml.write_text(texto, encoding="utf-8")
    monkeypatch.setattr(modulo, "LIGAS_TOML", toml)
    return normalizar(crus)


def test_a_liga_fora_do_ligas_toml_entra_com_o_que_a_fonte_diz(
    crus: DadosCrus, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dados = com_o_toml(crus, SO_O_BRASILEIRAO, tmp_path, monkeypatch)
    assert len(dados.ligas) == 12
    assert dados.descartes == {}
    # O ligas.toml primeiro; as que ele não conhece depois, pelo id.
    assert list(dados.ligas)[:3] == ["brasileirao_serie_a", "belgian_pro_league", "bundesliga"]

    italiana = dados.ligas["serie_a"]
    assert (italiana.nome, italiana.pais, italiana.zonas) == ("Serie A", None, [])
    assert italiana.temporada_atual.rotulo == "2026/27"  # a temporada tem jogos em 2027
    # O nome é o da classificação da fonte; sem ela, o id legível.
    assert dados.ligas["champions_league"].nome == "UEFA Champions League"
    assert dados.ligas["epl"].nome == "Premier League"
    assert dados.ligas["belgian_pro_league"].nome == "Belgian Pro League"
    assert dados.ligas["brasileirao_serie_a"].temporada_atual.rotulo == "2026"
    oficial = dados.classificacoes_oficiais[("serie_a", 2026)]
    assert all(linha.zona is None for linha in oficial.linhas)


def test_a_liga_do_ligas_toml_que_sumiu_da_fonte_so_fica_no_log(
    crus: DadosCrus, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    texto = SO_O_BRASILEIRAO + '\n[liga_extinta]\nnome = "Liga Extinta"\npais = "Lugar"\n'
    dados = com_o_toml(crus, texto, tmp_path, monkeypatch)
    assert "liga_extinta" not in dados.ligas
    assert len(dados.ligas) == 12
    assert dados.descartes == {"liga:liga_extinta": 1}


@pytest.mark.parametrize(
    ("ligas", "esperado"),
    [
        # A liga nova no bucket não tira o slug puro do time que já existia.
        (("liga_nova", "epl"), {"novo": "arsenal-liga-nova", "velho": "arsenal"}),
        (("epl", "liga_nova"), {"novo": "arsenal", "velho": "arsenal-liga-nova"}),
        # Empate (as duas fora da ordem, ou na mesma liga): as duas levam a liga junto.
        (("outra", "liga_nova"), {"novo": "arsenal-outra", "velho": "arsenal-liga-nova"}),
    ],
)
def test_no_nome_repetido_o_slug_puro_fica_com_a_liga_que_vem_antes(
    ligas: tuple[str, str], esperado: dict[str, str]
) -> None:
    linhas = [
        {"team_id": "novo", "team_name": "Arsenal", "league_id": ligas[0]},
        {"team_id": "velho", "team_name": "Arsenal", "league_id": ligas[1]},
    ]
    ordem = ["epl"] if "epl" in ligas else []
    assert modulo._ids_dos_times(linhas, ordem) == esperado  # noqa: SLF001


def test_os_ids_dos_times_nao_dependem_das_outras_ligas(dados: DadosFutebol) -> None:
    """O time do coração fica salvo pelo id: um nome repetido em outra liga não pode mudá-lo.
    Se uma amostra nova trouxer o caso, este teste pede a decisão antes do deploy."""
    com_sufixo = [t.id for t in dados.times.values() if t.id.endswith(f"-{slug(t.liga_id)}")]
    assert com_sufixo == []


def test_os_fatores_de_uma_liga_nova_com_modelo_entram_pelo_manifesto() -> None:
    manifesto = {
        "files": [
            {"path": "gold/match_features_epl.parquet"},
            {"path": "gold/match_features_liga_nova.parquet"},
            {"path": "gold/match_training_liga_nova.parquet"},
            {"path": "silver/matches.csv"},
        ]
    }
    assert tabelas_de_fatores(manifesto) == (
        "gold/match_features_epl",
        "gold/match_features_liga_nova",
    )
    # Sem a lista de arquivos, os dois de sempre.
    assert tabelas_de_fatores({}) == (
        "gold/match_features_brasileirao",
        "gold/match_features_epl",
    )
