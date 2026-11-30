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


def _api():
    import sys

    sys.path.insert(0, str(SQL.parent / "modelo"))
    import api

    return api


def test_cada_liga_da_api_tem_fatia_na_gold_checada_e_exportada():
    # A API e o treino leem gold/match_features_<liga>.parquet do bucket: uma
    # liga na API sem a fatia na gold, nas regras ou na exportação não carrega
    gold = SQL / "04_gold"
    features = (gold / "06_create_poc_match_features.sql").read_text()
    treino = (gold / "07_create_poc_match_training.sql").read_text()
    checagens = SQL / "05_gold_checks"
    g6 = (checagens / "07_assert_g6_poc_split_sizes.sql").read_text()
    g7 = (checagens / "08_assert_g7_poc_predict_history.sql").read_text()
    g8 = (checagens / "09_assert_g8_training_labels.sql").read_text()
    exportar = (
        SQL.parent / "scripts" / "exportar_tabelas_publicas.sh"
    ).read_text()
    lista = re.search(r"^ligas=\(([^)]*)\)", exportar, re.M)
    assert lista is not None
    exportadas = set(lista.group(1).split())
    assert 'gold+=("match_features_$liga" "match_training_$liga")' in exportar

    for liga in _api().LIGAS.values():
        tabela = liga.gold.removeprefix("gold/").removesuffix(".parquet")
        fatia = tabela.removeprefix("match_features_")
        fonte = r"SELECT \* FROM `PROJECT\.gold\.match_features`"
        assert re.search(
            rf"gold\.{tabela}` AS\s+{fonte}"
            rf"\s+WHERE league_id = '{liga.league_id}';",
            features,
        ), liga.league_id
        assert f"gold.match_training_{fatia}` AS" in treino, liga.league_id
        assert f"FROM `PROJECT.gold.{tabela}` f" in treino, liga.league_id
        assert f"'{liga.league_id}'" in g6, liga.league_id
        assert f"'{liga.league_id}'" in g7, liga.league_id
        assert f"gold.match_training_{fatia}`" in g8, liga.league_id
        assert fatia in exportadas, liga.league_id


def test_competicao_de_cada_liga_da_api_e_a_da_silver():
    # O Dataflow acha a liga do evento pelo código do Football-Data.org
    texto = (SQL / "02_silver" / "04_create_table_matches.sql").read_text()
    inicio = texto.index("CASE _competition_code")
    codigos = dict(
        re.findall(r"WHEN '(\w+)'\s+THEN '(\w+)'", texto[inicio : inicio + 800])
    )
    for liga in _api().LIGAS.values():
        assert codigos.get(liga.competicao) == liga.league_id, liga.league_id


def test_api_tem_modelo_para_as_ligas_com_jogos_futuros():
    ligas = set(_api().LIGAS)
    assert ligas == {
        "brasileirao_serie_a",
        "epl",
        "serie_a",
        "la_liga",
        "bundesliga",
        "ligue_1",
        "eredivisie",
        "primeira_liga",
        "championship",
    }


def test_catalogo_de_ligas_sai_da_silver_e_vai_para_o_bucket():
    # A plataforma lista as ligas pelo bucket: uma liga nova em
    # silver.matches aparece no catálogo, com nome, sem mudar o site
    catalogo = (
        SQL / "04_gold" / "10_create_table_league_catalog.sql"
    ).read_text()
    regra = (
        SQL / "05_gold_checks" / "12_assert_g11_league_catalog_named.sql"
    ).read_text()
    exportar = (
        SQL.parent / "scripts" / "exportar_tabelas_publicas.sh"
    ).read_text()

    assert "TABLE `PROJECT.gold.league_catalog`" in catalogo
    assert "FROM `PROJECT.silver.matches`" in catalogo
    assert "`PROJECT.silver.leagues`" in catalogo
    assert "gold.league_catalog`" in regra
    assert "league_catalog" in exportar
