"""Dado ruim nunca derruba a carga: cada teste quebra a amostra real de um jeito e confere que só
aquela parte some, e que o descarte fica contado."""

import copy
import shutil
from collections.abc import Callable
from http.client import IncompleteRead
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from soccer_hub_api.futebol import fonte
from soccer_hub_api.futebol import normalizar as modulo
from soccer_hub_api.futebol.fonte import DadosCrus, Linha, Recorte, ler
from soccer_hub_api.futebol.normalizar import DadosFutebol, normalizar
from tests.futebol.conftest import AMOSTRA


@pytest.fixture(scope="module")
def crus() -> DadosCrus:
    return ler(str(AMOSTRA))


def quebrar(crus: DadosCrus, tabela: str, mexer: Callable[[list[Linha]], None]) -> DadosCrus:
    tabelas = dict(crus.tabelas)
    tabelas[tabela] = copy.deepcopy(tabelas[tabela])
    mexer(tabelas[tabela])
    return DadosCrus(manifesto=crus.manifesto, tabelas=tabelas, ausentes=crus.ausentes)


def primeiro_jogo(crus: DadosCrus, liga: str) -> int:
    return next(i for i, j in enumerate(crus.tabelas["silver/matches"]) if j["league_id"] == liga)


def so_jogam_na(dados: DadosFutebol, liga: str) -> set[str]:
    ligas: dict[str, set[str]] = {}
    for p in dados.partidas:
        for time in (p.mandante, p.visitante):
            ligas.setdefault(time.id, set()).add(p.liga_id)
    return {time for time, delas in ligas.items() if delas == {liga}}


def jogos_da_liga(dados: DadosFutebol, liga: str) -> int:
    return sum(p.liga_id == liga for p in dados.partidas)


def test_a_amostra_real_nao_descarta_nada(dados: DadosFutebol) -> None:
    assert dados.descartes == {}


def test_o_jogo_com_time_desconhecido_sai_sozinho(crus: DadosCrus, dados: DadosFutebol) -> None:
    i = primeiro_jogo(crus, "epl")

    def mexer(jogos: list[Linha]) -> None:
        jogos[i]["home_team_id"] = "time-que-nao-existe"

    quebrado = normalizar(quebrar(crus, "silver/matches", mexer))
    assert len(quebrado.partidas) == len(dados.partidas) - 1
    assert quebrado.descartes == {"silver/matches:epl": 1}
    assert quebrado.ligas.keys() == dados.ligas.keys()


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("kickoff_utc", None),
        ("kickoff_utc", "ontem à noite"),
        ("season", None),
        ("season", "dois mil e vinte e seis"),
    ],
)
def test_o_jogo_fora_do_formato_sai_sozinho(
    crus: DadosCrus, dados: DadosFutebol, campo: str, valor: object
) -> None:
    i = next(
        i
        for i, j in enumerate(crus.tabelas["silver/matches"])
        if j["league_id"] == "brasileirao_serie_a" and j["status"] == "finished"
    )

    def mexer(jogos: list[Linha]) -> None:
        jogos[i][campo] = valor

    quebrado = normalizar(quebrar(crus, "silver/matches", mexer))
    assert len(quebrado.partidas) == len(dados.partidas) - 1
    assert quebrado.descartes == {"silver/matches:brasileirao_serie_a": 1}


def test_a_tabela_opcional_sem_uma_coluna_vem_vazia(crus: DadosCrus, dados: DadosFutebol) -> None:
    def mexer(linhas: list[Linha]) -> None:
        for linha in linhas:
            del linha["home_shots"]

    quebrado = normalizar(quebrar(crus, "silver/match_stats", mexer))
    assert quebrado.estatisticas == {}
    assert not any(liga.cobertura.estatisticas for liga in quebrado.ligas.values())
    assert quebrado.descartes == {"silver/match_stats": len(dados.estatisticas)}
    assert len(quebrado.partidas) == len(dados.partidas)
    assert quebrado.mercados == dados.mercados


@pytest.mark.parametrize(
    ("tabela", "campo", "valor"),
    [
        ("silver/news_articles", "published_at", None),
        ("gold/predictions", "prob_home", "alta"),
        ("silver/match_goals", "elapsed", None),
        ("silver/match_odds", "pinnacle_home_win", "x"),
    ],
)
def test_a_linha_quebrada_de_uma_tabela_opcional_sai_sozinha(
    crus: DadosCrus, dados: DadosFutebol, tabela: str, campo: str, valor: object
) -> None:
    def mexer(linhas: list[Linha]) -> None:
        for linha in linhas:
            linha[campo] = valor

    quebrado = normalizar(quebrar(crus, tabela, mexer))
    assert quebrado.descartes.get(tabela, 0) > 0
    assert len(quebrado.partidas) == len(dados.partidas)
    assert quebrado.ligas.keys() == dados.ligas.keys()


def test_a_liga_sem_jogos_sai_e_as_outras_ficam(crus: DadosCrus, dados: DadosFutebol) -> None:
    def mexer(jogos: list[Linha]) -> None:
        jogos[:] = [j for j in jogos if j["league_id"] != "la_liga"]

    quebrado = normalizar(quebrar(crus, "silver/matches", mexer))
    assert quebrado.ligas.keys() == dados.ligas.keys() - {"la_liga"}
    assert quebrado.descartes == {"liga:la_liga": 1}


def test_a_liga_que_nao_fecha_sai_com_os_jogos_e_os_times(
    crus: DadosCrus, dados: DadosFutebol, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = modulo._liga  # noqa: SLF001

    def liga(liga_id: str, *args: object) -> object:
        if liga_id == "epl":
            raise ValueError
        return original(liga_id, *args)  # pyright: ignore[reportArgumentType]

    monkeypatch.setattr(modulo, "_liga", liga)
    quebrado = normalizar(crus)
    assert "epl" not in quebrado.ligas
    assert jogos_da_liga(quebrado, "epl") == 0
    assert jogos_da_liga(quebrado, "brasileirao_serie_a") == jogos_da_liga(
        dados, "brasileirao_serie_a"
    )
    so_da_epl = so_jogam_na(dados, "epl")
    assert so_da_epl
    assert not so_da_epl & quebrado.times.keys()
    assert "arsenal" in quebrado.times  # também joga a Champions
    assert quebrado.descartes == {"liga:epl": 1}


def test_a_classificacao_oficial_que_nao_fecha_cai_para_a_calculada(
    crus: DadosCrus, dados: DadosFutebol
) -> None:
    def mexer(linhas: list[Linha]) -> None:
        for linha in linhas:
            if linha["league_id"] == "epl":
                linha["season"] = 1990

    quebrado = normalizar(quebrar(crus, "silver/standings", mexer))
    assert not any(liga == "epl" for liga, _ in quebrado.classificacoes_oficiais)
    assert "epl" in quebrado.ligas
    # A cobertura acompanha: a tela de ligas não pode dizer "oficial" para a calculada.
    assert dados.ligas["epl"].cobertura.classificacao_oficial
    assert not quebrado.ligas["epl"].cobertura.classificacao_oficial
    assert quebrado.descartes == {"silver/standings:epl": 1}


@pytest.fixture
def amostra_copiada(tmp_path: Path) -> Path:
    destino = tmp_path / AMOSTRA.name
    shutil.copytree(AMOSTRA, destino)
    return destino


def test_a_tabela_opcional_ausente_chega_vazia(amostra_copiada: Path) -> None:
    (amostra_copiada / "silver/match_weather.parquet").unlink()
    crus = ler(str(amostra_copiada))
    assert crus.ausentes == {"silver/match_weather"}
    dados = normalizar(crus)
    assert dados.climas == {}
    assert dados.descartes == {"silver/match_weather (ausente)": 1}


def test_a_tabela_opcional_sem_uma_coluna_chega_vazia_na_leitura(amostra_copiada: Path) -> None:
    arquivo = amostra_copiada / "gold/predictions.parquet"
    pq.write_table(pq.read_table(arquivo).drop_columns(["match_id"]), arquivo)
    crus = ler(str(amostra_copiada))
    assert crus.ausentes == {"gold/predictions"}
    assert crus.tabelas["gold/predictions"] == []
    assert crus.tabelas["silver/match_stats"]


def test_o_download_cortado_de_uma_tabela_opcional_chega_vazio(
    amostra_copiada: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = fonte._ler_parquet  # noqa: SLF001

    def ler_parquet(raiz: str, caminho: str) -> object:
        if caminho == "silver/match_weather.parquet":
            raise IncompleteRead(b"")
        return original(raiz, caminho)

    monkeypatch.setattr(fonte, "_ler_parquet", ler_parquet)
    assert ler(str(amostra_copiada)).ausentes == {"silver/match_weather"}


def test_sem_noticias_a_tabela_vem_vazia_e_nao_ausente(amostra_copiada: Path) -> None:
    arquivo = amostra_copiada / "silver/news_articles.parquet"
    pq.write_table(pq.read_table(arquivo).slice(0, 0), arquivo)
    crus = ler(str(amostra_copiada), Recorte(noticias_por_idioma=150))
    assert crus.tabelas["silver/news_articles"] == []
    assert crus.ausentes == frozenset()


def test_sem_a_coluna_do_resumo_da_faixa_as_noticias_chegam_sem_ele(dados: DadosFutebol) -> None:
    # A amostra é anterior à coluna `ticker_summary`, como o bucket de hoje.
    colunas = pq.read_schema(AMOSTRA / "silver/news_articles.parquet").names
    assert "ticker_summary" not in colunas
    assert dados.noticias
    assert all(n.resumo_ticker is None for n in dados.noticias)


def test_com_a_coluna_do_resumo_da_faixa_ele_chega_na_noticia(amostra_copiada: Path) -> None:
    arquivo = amostra_copiada / "silver/news_articles.parquet"
    tabela = pq.read_table(arquivo)
    # A primeira com resumo, a segunda com texto vazio e o resto nulo, como o pipeline grava.
    resumos = ["Uma frase sobre o jogo.", "", *([None] * (tabela.num_rows - 2))]
    pq.write_table(tabela.append_column("ticker_summary", pa.array(resumos, pa.string())), arquivo)
    dados = normalizar(ler(str(amostra_copiada)))
    assert dados.descartes == {}
    por_id = {n.id: n for n in dados.noticias}
    ids = [str(i) for i in tabela["article_id"].to_pylist()[:3]]
    assert [por_id[i].resumo_ticker for i in ids] == ["Uma frase sobre o jogo.", None, None]


def test_a_tabela_obrigatoria_ausente_falha_a_leitura(amostra_copiada: Path) -> None:
    (amostra_copiada / "silver/teams.parquet").unlink()
    with pytest.raises(FileNotFoundError):
        ler(str(amostra_copiada))


def test_a_liga_fora_do_recorte_nao_conta_como_descarte(crus: DadosCrus) -> None:
    so_a_epl = normalizar(crus, recorte=Recorte(ligas=frozenset({"epl"})))
    assert so_a_epl.ligas.keys() == {"epl"}
    assert so_a_epl.descartes == {}
    oculta = Recorte(ocultas=frozenset({"epl"}))
    lida = ler(str(AMOSTRA), oculta)
    # A oculta nem vira objeto Python: sai na leitura, no Arrow.
    assert not any(j["league_id"] == "epl" for j in lida.tabelas["silver/matches"])
    sem_a_epl = normalizar(lida, recorte=oculta)
    assert "epl" not in sem_a_epl.ligas
    assert sem_a_epl.descartes == {}
