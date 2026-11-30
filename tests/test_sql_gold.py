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


def test_gold_da_la_liga_tem_features_treino_e_checagens():
    features = (
        SQL / "04_gold" / "06_create_poc_match_features.sql"
    ).read_text()
    treino = (SQL / "04_gold" / "07_create_poc_match_training.sql").read_text()
    g6 = (
        SQL / "05_gold_checks" / "07_assert_g6_poc_split_sizes.sql"
    ).read_text()
    g7 = (
        SQL / "05_gold_checks" / "08_assert_g7_poc_predict_history.sql"
    ).read_text()
    g8 = (
        SQL / "05_gold_checks" / "09_assert_g8_training_labels.sql"
    ).read_text()

    assert "gold.match_features_la_liga`" in features
    assert "league_id = 'la_liga'" in features
    assert "gold.match_training_la_liga`" in treino
    assert "'la_liga'" in g6
    assert "'la_liga'" in g7
    assert "gold.match_training_la_liga`" in g8

    assert "gold.match_features_serie_a`" in features
    assert "league_id = 'serie_a'" in features
    assert "gold.match_training_serie_a`" in treino
    assert "'serie_a'" in g6
    assert "'serie_a'" in g7
    assert "gold.match_training_serie_a`" in g8
