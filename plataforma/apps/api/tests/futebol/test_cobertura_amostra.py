"""A amostra tem de cobrir todos os casos que as telas precisam mostrar.

Cada teste é um caso real que a plataforma trata. Se uma amostra nova perder um deles, a tela
correspondente deixa de ser testada com dado real, e o teste falha antes disso passar.
"""

import json

import duckdb
import pytest

from tests.futebol.conftest import AMOSTRA

JOGOS = f"'{AMOSTRA}/silver/matches.parquet'"


def contar(consulta: str) -> int:
    linha = duckdb.sql(consulta).fetchone()
    assert linha is not None
    return int(linha[0])


def existe(tabela: str, condicao: str = "true") -> bool:
    return contar(f"SELECT count(*) FROM '{AMOSTRA}/{tabela}.parquet' WHERE {condicao}") > 0


def test_o_manifesto_confere_com_os_arquivos() -> None:
    manifesto = json.loads((AMOSTRA / "_manifest.json").read_text(encoding="utf-8"))
    assert manifesto["version"] == AMOSTRA.name
    for arquivo in manifesto["files"]:
        linhas = contar(f"SELECT count(*) FROM '{AMOSTRA}/{arquivo['path']}'")
        assert linhas == arquivo["rows"], arquivo["path"]


@pytest.mark.parametrize(
    "tabela",
    [
        "silver/match_stats",
        "silver/match_odds",
        "silver/match_goals",
        "silver/match_tactics",
        "silver/match_weather",
        "gold/match_features_brasileirao",
        "gold/match_features_epl",
        "gold/match_features_serie_a",
        "gold/match_features_championship",
    ],
)
def test_cada_bloco_do_jogo_tem_dado_real(tabela: str) -> None:
    assert existe(tabela, f"match_id IN (SELECT match_id FROM {JOGOS})")


@pytest.mark.parametrize(
    ("liga", "status"),
    [
        ("brasileirao_serie_a", "scheduled"),
        ("brasileirao_serie_a", "finished"),
        ("epl", "scheduled"),
        ("epl", "finished"),
        ("serie_a", "scheduled"),
    ],
)
def test_ha_predicao_do_modelo_feita_antes_do_jogo(liga: str, status: str) -> None:
    assert existe(
        "gold/predictions",
        f"league_id = '{liga}' AND prevista_antes_do_jogo AND match_id IN "
        f"(SELECT match_id FROM {JOGOS} WHERE status = '{status}')",
    )


def test_ha_predicao_do_replay_sem_prova_de_que_veio_antes_do_jogo() -> None:
    assert existe(
        "gold/predictions",
        "mode = 'replay' AND NOT prevista_antes_do_jogo AND features_antes_do_jogo IS NULL "
        f"AND match_id IN (SELECT match_id FROM {JOGOS})",
    )


@pytest.mark.parametrize("padrao", ["[%", "%-%"])
def test_o_placar_por_tempo_vem_nos_dois_formatos(padrao: str) -> None:
    assert existe("silver/matches", f"linescore_home LIKE '{padrao}'")


@pytest.mark.parametrize("status", ["scheduled", "finished"])
def test_ha_jogos_agendados_e_encerrados(status: str) -> None:
    assert existe("silver/matches", f"status = '{status}'")


def test_o_confronto_se_repete_na_temporada_e_so_a_data_separa() -> None:
    def repetidos(chave: str) -> int:
        return contar(
            f"SELECT count(*) FROM (SELECT {chave}, home_team_id, away_team_id FROM {JOGOS} "
            "GROUP BY ALL HAVING count(*) > 1)"
        )

    assert repetidos("league_id, season") > 0
    assert repetidos("league_id, kickoff_utc::date") == 0


def test_ha_liga_sem_classificacao_oficial() -> None:
    oficiais = f"SELECT league_id FROM '{AMOSTRA}/silver/standings.parquet'"
    assert existe("silver/matches", f"league_id NOT IN ({oficiais})")


def test_ha_time_sem_escudo() -> None:
    assert existe("silver/teams", "crest_url IS NULL")


def test_todo_time_dos_jogos_esta_na_tabela_de_times() -> None:
    times = f"SELECT team_id FROM '{AMOSTRA}/silver/teams.parquet'"
    assert not existe("silver/matches", f"home_team_id NOT IN ({times})")
    assert not existe("silver/matches", f"away_team_id NOT IN ({times})")


def test_ha_historico_para_os_ultimos_cinco_confrontos() -> None:
    pares = contar(
        "SELECT count(*) FROM (SELECT least(home_team_id, away_team_id) a, "
        f"greatest(home_team_id, away_team_id) b FROM {JOGOS} WHERE status = 'finished' "
        "GROUP BY ALL HAVING count(*) >= 5)"
    )
    assert pares > 0


def test_ha_temporada_anterior_completa_em_cada_liga() -> None:
    def ligas(condicao: str) -> int:
        return contar(
            f"SELECT count(*) FROM (SELECT league_id FROM {JOGOS} WHERE season = 2025 "
            f"GROUP BY 1 HAVING {condicao})"
        )

    # A Champions entrou no bucket só na temporada atual e fica de fora.
    assert ligas("true") == 11
    assert ligas("bool_and(status = 'finished')") == 11


def test_ha_liga_sem_classificacao_oficial_nem_predicao() -> None:
    belga = "league_id = 'belgian_pro_league'"
    assert existe("silver/matches", belga)
    assert not existe("silver/standings", belga)
    assert not existe("gold/predictions", belga)


def test_ha_copa_so_com_a_temporada_atual() -> None:
    assert existe("silver/matches", "league_id = 'champions_league'")
    assert not existe("silver/matches", "league_id = 'champions_league' AND season < 2026")


def test_as_noticias_tem_os_tres_idiomas() -> None:
    idiomas = contar(
        f"SELECT count(DISTINCT language) FROM '{AMOSTRA}/silver/news_articles.parquet'"
    )
    assert idiomas == 3
