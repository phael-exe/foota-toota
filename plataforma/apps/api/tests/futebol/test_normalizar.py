"""Cada armadilha dos dados do time de dados, tratada pela normalização."""

from datetime import UTC, datetime

import pytest

from soccer_hub_api.futebol.normalizar import (
    DadosFutebol,
    _predicoes,
    _utc,
    e_futebol,
    intervalo,
    lado_do_gol,
    rodada,
    rotulo_temporada,
    status,
)
from soccer_hub_domain.futebol import Placar, Time


def _time(nome: str, curto: str | None = None) -> Time:
    return Time(
        id=nome.lower(),
        nome=nome,
        nome_curto=curto or nome,
        sigla=None,
        escudo_url=None,
        liga_id="epl",
        pais=None,
    )


@pytest.mark.parametrize(
    ("bruta", "esperada"),
    [("7", 7), ("Regular Season - 9", 9), (None, None), ("", None), ("Group A", None)],
)
def test_a_rodada_nos_dois_formatos(bruta: str | None, esperada: int | None) -> None:
    assert rodada(bruta) == esperada


@pytest.mark.parametrize(
    ("mandante", "visitante", "esperado"),
    [
        ("0-2", "2-0", Placar(mandante=0, visitante=2)),  # Football-Data.co.uk: o intervalo
        ("[1, 2]", "[0, 1]", Placar(mandante=1, visitante=0)),  # gols de cada tempo
        ("[2]", "[1]", None),  # um tempo só: é o placar final, não diz o intervalo
        (None, None, None),
    ],
)
def test_o_intervalo_nos_dois_formatos(
    mandante: str | None, visitante: str | None, esperado: Placar | None
) -> None:
    assert intervalo(mandante, visitante) == esperado


def test_agendada_com_horario_passado_vira_a_confirmar() -> None:
    agora = datetime(2026, 10, 19, 12, 0, tzinfo=UTC)
    assert status("scheduled", datetime(2026, 10, 19, 8, 0, tzinfo=UTC), agora) == "a_confirmar"
    assert status("scheduled", datetime(2026, 10, 19, 11, 0, tzinfo=UTC), agora) == "agendada"
    assert status("postponed", datetime(2026, 10, 1, tzinfo=UTC), agora) == "adiada"


def test_em_andamento_e_ao_vivo_ate_a_duracao_maxima() -> None:
    agora = datetime(2026, 10, 19, 12, 0, tzinfo=UTC)
    assert status("in_play", datetime(2026, 10, 19, 11, 0, tzinfo=UTC), agora) == "ao_vivo"
    # O ao vivo que o arquivo esqueceu não fica "ao vivo" para sempre.
    assert status("in_play", datetime(2026, 10, 19, 8, 0, tzinfo=UTC), agora) == "a_confirmar"


@pytest.mark.parametrize(
    ("apelido", "lado"),
    [("Wolves", "mandante"), ("Brighton", "visitante"), ("Newcastle", None)],
)
def test_o_gol_casa_o_apelido_com_o_time(apelido: str, lado: str | None) -> None:
    wolves = _time("Wolverhampton Wanderers", "Wolves")
    brighton = _time("Brighton & Hove Albion", "Brighton Hove")
    assert lado_do_gol(apelido, wolves, brighton) == lado


def test_rotulo_da_temporada() -> None:
    assert rotulo_temporada(2026, "ano") == "2026"
    assert rotulo_temporada(2026, "ano_e_seguinte") == "2026/27"
    assert rotulo_temporada(2099, "ano_e_seguinte") == "2099/00"


def test_com_a_amostra_o_agora_e_a_hora_da_exportacao(dados: DadosFutebol) -> None:
    assert dados.agora == datetime(2026, 11, 30, 9, 24, 35, tzinfo=UTC)


def test_toda_partida_tem_uma_chave_unica_mesmo_com_o_confronto_repetido(
    dados: DadosFutebol,
) -> None:
    ids = [p.id for p in dados.partidas]
    assert len(ids) == len(set(ids))
    escocia = [p for p in dados.partidas if p.liga_id == "scottish_premiership"]
    pares = [(p.temporada, p.mandante.id, p.visitante.id) for p in escocia]
    assert len(pares) > len(set(pares))  # o confronto se repete; só a data separa


def test_todo_time_tem_um_slug_unico(dados: DadosFutebol) -> None:
    assert len(dados.times) == len({t.id for t in dados.times.values()})


def test_o_horario_sem_fuso_da_fonte_e_utc() -> None:
    assert _utc(datetime(2026, 10, 19, 23, 30)) == datetime(2026, 10, 19, 23, 30, tzinfo=UTC)


def test_o_gol_que_casa_com_os_dois_times_fica_de_fora() -> None:
    mineiro = _time("Atlético Mineiro", "Atlético-MG")
    goianiense = _time("Atlético Goianiense", "Atlético-GO")
    assert lado_do_gol("Atlético", mineiro, goianiense) is None
    assert lado_do_gol("Atlético Goianiense", mineiro, goianiense) == "visitante"


@pytest.mark.parametrize(
    ("prevista_antes", "features_antes", "entra"),
    [(True, True, True), (True, None, True), (False, True, True), (False, None, False)],
)
def test_so_entra_a_predicao_com_prova_de_que_veio_antes_do_jogo(
    prevista_antes: bool, features_antes: bool | None, entra: bool
) -> None:
    linha = {
        "match_id": "m1",
        "prob_home": 0.5,
        "prob_draw": 0.25,
        "prob_away": 0.25,
        "model_name": "boosted_tree_epl",
        "model_version": "1",
        "predicted_at": datetime(2026, 10, 1, tzinfo=UTC),
        "prevista_antes_do_jogo": prevista_antes,
        "features_antes_do_jogo": features_antes,
    }
    assert ("chave" in _predicoes([linha], {"m1": "chave"})) is entra


def test_o_bloco_de_gols_so_existe_quando_os_gols_somam_o_placar(dados: DadosFutebol) -> None:
    partidas = {p.id: p for p in dados.partidas}
    assert dados.gols
    for chave, gols in dados.gols.items():
        placar = partidas[chave].placar
        assert placar is not None
        mandante = sum(g.lado == "mandante" for g in gols)
        assert (mandante, len(gols) - mandante) == (placar.mandante, placar.visitante)
    # Aston Villa x Liverpool tem 6 gols na fonte e placar 0 x 0: o bloco sai.
    assert "epl/2026-05-15/aston-villa-x-liverpool" not in dados.gols


def test_o_mercado_vem_das_odds_normalizadas(dados: DadosFutebol) -> None:
    for mercado in dados.mercados.values():
        p = mercado.probabilidades
        assert p.mandante + p.empate + p.visitante == pytest.approx(1)


def test_as_predicoes_sao_as_do_modelo_e_o_replay_fica_de_fora(dados: DadosFutebol) -> None:
    previstas = [p for p in dados.partidas if p.predicao]
    assert {"agendada", "encerrada"} <= {p.status for p in previstas}
    # Um modelo por liga: as 9 com jogos futuros nas fontes do time de dados.
    assert {p.predicao.modelo for p in previstas if p.predicao} == {
        f"boosted_tree_{liga}"
        for liga in (
            "brasileirao",
            "epl",
            "la_liga",
            "serie_a",
            "bundesliga",
            "ligue_1",
            "primeira_liga",
            "eredivisie",
            "championship",
        )
    }
    # O prediction_id vem junto: é o mesmo do log da API do modelo.
    assert all(p.predicao and p.predicao.id for p in previstas)
    # Jogo de 07/10 que o replay da demo previu em 11/11, com o resultado já conhecido.
    replay = next(
        p
        for p in dados.partidas
        if p.id.startswith("brasileirao_serie_a/2026-10-07/internacional-x-")
    )
    assert replay.predicao is None


def test_a_cobertura_diz_o_que_cada_liga_tem(dados: DadosFutebol) -> None:
    escocia = dados.ligas["scottish_premiership"].cobertura
    assert not escocia.classificacao_oficial
    assert escocia.estatisticas
    assert dados.ligas["epl"].cobertura.gols
    assert dados.ligas["brasileirao_serie_a"].cobertura.escalacao
    assert dados.ligas["la_liga"].cobertura.predicoes
    assert dados.ligas["la_liga"].cobertura.fatores  # os atributos de toda liga com modelo
    assert not escocia.predicoes and not escocia.fatores


def test_a_classificacao_oficial_traz_as_zonas(dados: DadosFutebol) -> None:
    brasileirao = dados.classificacoes_oficiais[("brasileirao_serie_a", 2026)]
    assert brasileirao.oficial
    primeira, ultima = brasileirao.linhas[0], brasileirao.linhas[-1]
    assert primeira.zona is not None and primeira.zona.tipo == "continental"
    assert ultima.zona is not None and ultima.zona.tipo == "rebaixamento"


@pytest.mark.parametrize(
    ("feed", "url", "futebol"),
    [
        ("guardian_football", "https://www.theguardian.com/sport/2026/x", True),
        ("gnews_brasileirao", "https://news.google.com/x", True),
        ("sky_sports", "https://www.skysports.com/football/news/x", True),
        ("sky_sports", "https://www.skysports.com/boxing/news/x", False),
        ("bbc_sport", "https://www.bbc.com/sport/football/articles/x", True),
        ("bbc_sport", "https://www.bbc.com/sport/formula1/articles/x", False),
        ("ge_globo", "https://ge.globo.com/futebol/times/flamengo/noticia/x", True),
        ("ge_globo", "https://ge.globo.com/futebol-internacional/noticia/x", True),
        ("ge_globo", "https://ge.globo.com/formula-1/noticia/x", False),
        ("gazeta_esportiva", "https://www.gazetaesportiva.com/times/palmeiras/x", True),
        ("metropoles", "https://www.metropoles.com/esportes/volei-x", False),
    ],
)
def test_a_noticia_de_futebol_pelo_feed_e_pela_secao(feed: str, url: str, futebol: bool) -> None:
    assert e_futebol(feed, url) is futebol


@pytest.mark.parametrize(
    ("titulo", "futebol"),
    [
        ("Palmeiras e Flamengo vencem na rodada", True),
        ("Chances do Brasileirão: potencial de título do Flamengo", True),
        ("Final do futebol americano universitário", False),
        ("Taça Brasil de Futsal Feminino define semifinais", False),
        ("Campeonato de futebol de areia define finalistas", False),
        ("NFL: Chargers x Chiefs ao vivo", False),
        ("Sesi-Bauru x Mackenzie pela Superliga de vôlei", False),
    ],
)
def test_nos_feeds_gerais_o_titulo_decide(titulo: str, futebol: bool) -> None:
    url = "https://www.metropoles.com/esportes/materia"
    assert e_futebol("metropoles", url, titulo, ["Palmeiras", "Flamengo"]) is futebol


def test_o_nome_do_time_corrigido_mantem_o_id(dados: DadosFutebol) -> None:
    mineiro = dados.times["atletico-mg"]
    assert (mineiro.nome, mineiro.nome_curto) == ("Atlético Mineiro", "Atlético-MG")
    assert dados.times["sao-paulo"].nome == "São Paulo"
    # Sem correção, fica o que a fonte traz.
    assert dados.times["flamengo"].nome == "Flamengo"
