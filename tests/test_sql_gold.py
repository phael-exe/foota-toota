"""SQL da gold: as colunas que a API do modelo devolve existem na gold."""

import re
from pathlib import Path


SQL = Path(__file__).resolve().parent.parent / "sql"


def test_gold_de_features_tem_features_ate():
    texto = (SQL / "04_gold" / "03_create_table_match_features.sql").read_text()
    assert "features_ate" in re.findall(r"\bAS (\w+)", texto)


def test_regra_g9_confere_features_ate():
    regra = (
        SQL / "05_gold_checks" / "10_assert_g9_features_ate_before_kickoff.sql"
    )
    assert "features_ate >= kickoff_utc" in regra.read_text()


def test_features_tem_o_elo_calculado_antes_delas():
    gold = SQL / "04_gold"
    nomes = sorted(p.name for p in gold.glob("*.sql"))
    assert nomes.index("02a_create_table_match_elo.sql") < nomes.index(
        "03_create_table_match_features.sql"
    )
    texto = (gold / "03_create_table_match_features.sql").read_text()
    colunas = set(re.findall(r"\be\.(elo_\w+)", texto))
    assert colunas == {"elo_home", "elo_away", "elo_diff", "elo_p_home"}


def test_features_tem_as_probabilidades_do_mercado():
    texto = (SQL / "04_gold" / "03_create_table_match_features.sql").read_text()
    colunas = set(re.findall(r"\bo\.(odds_p_\w+)", texto))
    assert colunas == {"odds_p_home", "odds_p_draw", "odds_p_away"}
    assert "silver.match_odds`" in texto


def test_gold_de_estatisticas_cobre_times_e_jogadores_com_checagem():
    times = (
        SQL / "04_gold" / "08_create_table_team_season_stats.sql"
    ).read_text()
    jogadores = (
        SQL / "04_gold" / "09_create_table_player_season_stats.sql"
    ).read_text()
    regra = (
        SQL / "05_gold_checks" / "11_assert_g10_stats_tables_populated.sql"
    ).read_text()

    assert "gold.team_season_stats`" in times
    assert "gold.player_season_stats`" in jogadores
    assert "gold.team_season_stats`" in regra
    assert "gold.player_season_stats`" in regra

