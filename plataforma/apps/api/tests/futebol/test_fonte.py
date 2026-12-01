"""O recorte na leitura: só o que a plataforma mostra chega à normalização."""

from soccer_hub_api.futebol.fonte import Recorte, ler
from tests.futebol.conftest import AMOSTRA


def test_sem_recorte_vem_a_fonte_inteira() -> None:
    crus = ler(str(AMOSTRA))
    assert {j["league_id"] for j in crus.tabelas["silver/matches"]} >= {"epl", "la_liga"}


def test_o_recorte_filtra_ligas_temporadas_e_os_detalhes_dos_jogos() -> None:
    crus = ler(str(AMOSTRA), Recorte(ligas=frozenset({"epl"}), temporada_minima=2026))
    jogos = crus.tabelas["silver/matches"]
    assert jogos
    assert {(j["league_id"], j["season"] >= 2026) for j in jogos} == {("epl", True)}
    ids = {j["match_id"] for j in jogos}
    for tabela in ("silver/match_stats", "silver/match_goals", "gold/match_features_epl"):
        assert crus.tabelas[tabela]
        assert {linha["match_id"] for linha in crus.tabelas[tabela]} <= ids
    assert not crus.tabelas["gold/match_features_brasileirao"]
    times = {j["home_team_id"] for j in jogos} | {j["away_team_id"] for j in jogos}
    assert {t["team_id"] for t in crus.tabelas["silver/teams"]} == times
    assert {c["league_id"] for c in crus.tabelas["silver/standings"]} == {"epl"}


def test_as_noticias_vem_sem_o_texto_e_limitadas_por_idioma() -> None:
    noticias = ler(str(AMOSTRA), Recorte(noticias_por_idioma=5)).tabelas["silver/news_articles"]
    por_idioma: dict[str, list[str]] = {}
    for n in noticias:
        por_idioma.setdefault(n["language"], []).append(n["published_at"])
        assert "content_body" not in n
    assert len(por_idioma) == 3
    assert all(len(datas) == 5 for datas in por_idioma.values())
    # As mais recentes de cada idioma.
    todas = ler(str(AMOSTRA)).tabelas["silver/news_articles"]
    for idioma, datas in por_idioma.items():
        recentes = sorted(
            (n["published_at"] for n in todas if n["language"] == idioma), reverse=True
        )
        assert sorted(datas, reverse=True) == recentes[:5]
