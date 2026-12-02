"""A suíte de contrato do repositório de futebol.

Qualquer implementação de `RepositorioFutebol` carregada com a mesma amostra tem de passar aqui:
hoje a em memória; quando os dados de verdade entrarem, a nova entra no parâmetro do fixture e
só substitui a atual se passar nos mesmos testes. É isso que torna a troca uma migração segura.
"""

from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta
from functools import cache

import pytest

from soccer_hub_api.futebol.fonte import DadosCrus, ler
from soccer_hub_api.futebol.memoria import RepositorioMemoria, versao_dos_dados
from soccer_hub_api.futebol.normalizar import DadosFutebol
from soccer_hub_api.futebol.repositorio import FiltroPartidas, RepositorioFutebol
from soccer_hub_domain.futebol import LinhaClassificacao
from tests.futebol.conftest import AMOSTRA

pytestmark = pytest.mark.anyio

LIGAS = {
    "brasileirao_serie_a",
    "epl",
    "la_liga",
    "serie_a",
    "bundesliga",
    "ligue_1",
    "primeira_liga",
    "eredivisie",
    "champions_league",
    "championship",
    "scottish_premiership",
    "belgian_pro_league",
}


@cache
def _crus() -> DadosCrus:
    return ler(str(AMOSTRA))


def _memoria(dados: DadosFutebol) -> RepositorioFutebol:
    return RepositorioMemoria(dados, versao_dos_dados(_crus(), dados))


IMPLEMENTACOES: dict[str, Callable[[DadosFutebol], RepositorioFutebol]] = {"memoria": _memoria}


@pytest.fixture(params=sorted(IMPLEMENTACOES))
def repo(request: pytest.FixtureRequest, dados: DadosFutebol) -> RepositorioFutebol:
    return IMPLEMENTACOES[request.param](dados)


async def test_a_versao_e_a_da_amostra(repo: RepositorioFutebol) -> None:
    versao = await repo.versao()
    assert versao.versao == AMOSTRA.name
    assert versao.amostra
    assert versao.agora == versao.exportada_em


async def test_as_ligas_tem_tres_temporadas_e_a_atual_e_a_ultima(repo: RepositorioFutebol) -> None:
    ligas = await repo.ligas()
    assert {liga.id for liga in ligas} == LIGAS
    for liga in ligas:
        # A Champions entrou no bucket só na temporada atual.
        esperadas = [2026] if liga.id == "champions_league" else [2024, 2025, 2026]
        assert [t.ano for t in liga.temporadas] == esperadas
        assert liga.temporada_atual == liga.temporadas[-1]
    assert await repo.liga("nao-existe") is None


async def test_a_classificacao_oficial_vem_com_a_forma(repo: RepositorioFutebol) -> None:
    tabela = await repo.classificacao("epl")
    assert tabela is not None and tabela.oficial
    assert [linha.posicao for linha in tabela.linhas] == list(range(1, 21))
    assert all(len(linha.forma) <= 5 for linha in tabela.linhas)
    assert any(linha.forma for linha in tabela.linhas)


async def test_sem_a_oficial_a_classificacao_e_calculada(repo: RepositorioFutebol) -> None:
    escocia = await repo.classificacao("scottish_premiership")
    assert escocia is not None and not escocia.oficial
    assert len(escocia.linhas) == 12
    pontos = [linha.pontos for linha in escocia.linhas]
    assert pontos == sorted(pontos, reverse=True)
    anterior = await repo.classificacao("epl", 2025)
    assert anterior is not None and not anterior.oficial
    assert all(linha.jogos == 38 for linha in anterior.linhas)


@pytest.mark.parametrize("liga_id", ["brasileirao_serie_a", "epl", "la_liga"])
async def test_a_classificacao_calculada_bate_com_a_oficial(
    repo: RepositorioFutebol, dados: DadosFutebol, liga_id: str
) -> None:
    """Valida a regra de cálculo contra a fonte: mesmos números, time a time.

    A ordem pode diferir nos empates, porque cada liga desempata do seu jeito.
    """
    oficial = await repo.classificacao(liga_id)
    assert oficial is not None and oficial.oficial
    calculada = RepositorioMemoria(dados, await repo.versao()).calcular_classificacao(
        liga_id, oficial.temporada.ano
    )

    def numeros(linhas: list[LinhaClassificacao]) -> dict[str, tuple[int, ...]]:
        return {
            linha.time.id: (
                linha.jogos,
                linha.vitorias,
                linha.empates,
                linha.derrotas,
                linha.gols_pro,
                linha.gols_contra,
                linha.pontos,
            )
            for linha in linhas
        }

    assert numeros(calculada) == numeros(oficial.linhas)


async def test_a_temporada_que_nao_existe_nao_tem_classificacao(repo: RepositorioFutebol) -> None:
    assert await repo.classificacao("epl", 1999) is None
    assert await repo.classificacao("nao-existe") is None


async def test_filtra_as_partidas(repo: RepositorioFutebol) -> None:
    temporada = await repo.partidas(FiltroPartidas(liga_id="la_liga", temporada=2025))
    assert len(temporada) == 380
    inicios = [p.inicio for p in temporada]
    assert inicios == sorted(inicios)

    rodada = await repo.partidas(FiltroPartidas(liga_id="epl", temporada=2025, rodada=10))
    assert len(rodada) == 10 and all(p.rodada == 10 for p in rodada)

    versao = await repo.versao()
    semana = await repo.partidas(
        FiltroPartidas(de=versao.agora, ate=versao.agora + timedelta(days=7))
    )
    assert semana and all(
        versao.agora <= p.inicio < versao.agora + timedelta(days=7) for p in semana
    )

    encerradas = await repo.partidas(
        FiltroPartidas(liga_id="epl", status="encerrada", limite=5, mais_recentes_primeiro=True)
    )
    assert len(encerradas) == 5 and all(p.status == "encerrada" for p in encerradas)

    recentes = await repo.partidas(
        FiltroPartidas(time_id="arsenal", limite=3, mais_recentes_primeiro=True)
    )
    assert len(recentes) == 3
    assert recentes[0].inicio > recentes[-1].inicio
    assert all("arsenal" in (p.mandante.id, p.visitante.id) for p in recentes)


async def test_os_cartoes_trazem_a_forma_de_antes_de_cada_jogo(repo: RepositorioFutebol) -> None:
    filtro = FiltroPartidas(liga_id="epl", temporada=2026, limite=3, mais_recentes_primeiro=True)
    cartoes = await repo.cartoes(filtro)
    assert [c.partida.id for c in cartoes] == [p.id for p in await repo.partidas(filtro)]
    for cartao in cartoes:
        detalhe = await repo.partida(cartao.partida.id)
        assert detalhe is not None
        assert cartao.forma_mandante == [f.resultado for f in detalhe.forma_mandante]
        assert cartao.forma_visitante == [f.resultado for f in detalhe.forma_visitante]


async def test_os_times_da_liga_sao_os_da_temporada_atual(repo: RepositorioFutebol) -> None:
    times = await repo.times("epl")
    assert len(times) == 20
    assert [t.nome for t in times] == sorted(t.nome for t in times)
    assert all(t.liga_id == "epl" for t in times)
    assert len(await repo.times("scottish_premiership")) == 12
    assert await repo.times("nao-existe") == []


async def test_o_jogo_traz_so_os_blocos_que_existem(repo: RepositorioFutebol) -> None:
    epl = (
        await repo.partidas(
            FiltroPartidas(liga_id="epl", temporada=2025, limite=1, mais_recentes_primeiro=True)
        )
    )[0]
    detalhe = await repo.partida(epl.id)
    assert detalhe is not None
    assert detalhe.estatisticas is not None and detalhe.clima is not None
    assert detalhe.escalacao is None  # a Premier League não tem escalação

    brasileirao_2024 = (
        await repo.partidas(FiltroPartidas(liga_id="brasileirao_serie_a", temporada=2024, limite=1))
    )[0]
    com_escalacao = await repo.partida(brasileirao_2024.id)
    assert com_escalacao is not None
    assert com_escalacao.escalacao is not None and com_escalacao.estadio
    assert com_escalacao.estatisticas is None and com_escalacao.gols == []

    assert await repo.partida("epl/2026-01-01/nao-x-existe") is None


async def test_a_forma_sao_os_cinco_jogos_mais_recentes_antes_do_jogo(
    repo: RepositorioFutebol,
) -> None:
    jogo = (
        await repo.partidas(
            FiltroPartidas(liga_id="epl", temporada=2026, limite=1, mais_recentes_primeiro=True)
        )
    )[0]
    detalhe = await repo.partida(jogo.id)
    assert detalhe is not None
    anteriores = await repo.partidas(
        FiltroPartidas(time_id=jogo.mandante.id, ate=jogo.inicio, mais_recentes_primeiro=True)
    )
    encerrados = [p.id for p in anteriores if p.placar][:5]
    encerrados.reverse()  # a forma vai do mais antigo ao mais recente
    assert [f.partida_id for f in detalhe.forma_mandante] == encerrados


async def test_o_confronto_do_jogo_so_tem_jogos_de_antes_dele(repo: RepositorioFutebol) -> None:
    classicos = await repo.partidas(FiltroPartidas(time_id="celtic", temporada=2024))
    jogo = next(p for p in classicos if {p.mandante.id, p.visitante.id} == {"celtic", "rangers"})
    detalhe = await repo.partida(jogo.id)
    assert detalhe is not None
    assert all(p.inicio < jogo.inicio for p in detalhe.confronto.partidas)
    depois = await repo.confronto("celtic", "rangers")
    assert depois is not None and any(p.inicio > jogo.inicio for p in depois.partidas)


async def test_o_confronto_traz_os_ultimos_cinco(repo: RepositorioFutebol) -> None:
    confronto = await repo.confronto("celtic", "rangers")
    assert confronto is not None
    assert len(confronto.partidas) == 5
    assert confronto.vitorias_a + confronto.empates + confronto.vitorias_b == 5
    inicios = [p.inicio for p in confronto.partidas]
    assert inicios == sorted(inicios, reverse=True)
    assert await repo.confronto("celtic", "nao-existe") is None


async def test_o_time_traz_forma_proximos_jogos_e_desempenho(repo: RepositorioFutebol) -> None:
    detalhe = await repo.time("arsenal")
    assert detalhe is not None
    agora = (await repo.versao()).agora
    assert detalhe.posicao is not None
    assert len(detalhe.forma) == 10
    assert detalhe.proximas and all(
        p.status == "agendada" and p.inicio >= agora for p in detalhe.proximas
    )
    jogados = detalhe.em_casa.jogos + detalhe.fora.jogos
    tabela = await repo.classificacao("epl")
    assert tabela is not None
    linha = next(linha for linha in tabela.linhas if linha.time.id == "arsenal")
    assert jogados == linha.jogos
    assert await repo.time("nao-existe") is None


async def test_as_noticias_filtram_por_idioma(repo: RepositorioFutebol) -> None:
    espanhol = await repo.noticias("es-ES", limite=100)
    assert espanhol and all(n.idioma == "es-ES" for n in espanhol)
    todas = await repo.noticias(limite=10)
    assert len(todas) == 10
    datas = [n.publicada_em for n in todas]
    assert datas == sorted(datas, reverse=True)


async def test_as_noticias_separam_futebol_dos_outros_esportes(repo: RepositorioFutebol) -> None:
    futebol = await repo.noticias(limite=100, futebol=True)
    outras = await repo.noticias(limite=100, futebol=False)
    assert futebol and all(n.futebol for n in futebol)
    assert outras and not any(n.futebol for n in outras)


async def test_as_noticias_do_time_citam_o_time_no_titulo(repo: RepositorioFutebol) -> None:
    noticias = await repo.noticias_do_time("manchester-city", limite=100)
    assert noticias
    assert all(
        n.futebol and ("Man City" in n.titulo or "Manchester City" in n.titulo) for n in noticias
    )
    # O apelido do ligas.toml também vale.
    titulos = [n.titulo for n in await repo.noticias_do_time("manchester-united", limite=100) or []]
    assert any("Man Utd" in t for t in titulos)
    assert await repo.noticias_do_time("time-inventado") is None


async def test_o_ticker_sem_time_traz_as_de_futebol_mais_recentes(repo: RepositorioFutebol) -> None:
    ticker = await repo.noticias_ticker()
    assert len(ticker) == 10
    # A amostra não tem resumos para a faixa: ficam as 10 mais recentes de futebol.
    assert ticker == await repo.noticias(limite=10, futebol=True)
    assert len(await repo.noticias_ticker(limite=3)) == 3


async def test_o_ticker_com_time_traz_as_dele_primeiro(repo: RepositorioFutebol) -> None:
    do_time = await repo.noticias_do_time("flamengo", limite=100) or []
    assert 0 < len(do_time) < 10
    ticker = await repo.noticias_ticker("flamengo")
    assert len(ticker) == 10
    assert ticker[: len(do_time)] == do_time
    gerais = ticker[len(do_time) :]
    assert all(n.futebol and n not in do_time for n in gerais)
    datas = [n.publicada_em for n in gerais]
    assert datas == sorted(datas, reverse=True)
    assert len({n.id for n in ticker}) == len(ticker)
    # O limite vale também para as do time.
    muitas = await repo.noticias_do_time("manchester-city", limite=100) or []
    assert len(muitas) > 10
    assert await repo.noticias_ticker("manchester-city") == muitas[:10]


async def test_o_ticker_com_time_que_nao_existe_traz_as_gerais(repo: RepositorioFutebol) -> None:
    assert await repo.noticias_ticker("time-inventado") == await repo.noticias_ticker()


@pytest.mark.parametrize("implementacao", sorted(IMPLEMENTACOES))
async def test_o_ticker_prefere_as_resumidas(implementacao: str, dados: DadosFutebol) -> None:
    futebol = [n for n in dados.noticias if n.futebol]
    # Só a 12ª e a 15ª mais recentes têm o resumo da faixa: entram, e as 2 menos recentes sem ele
    # dão lugar a elas.
    resumidas = {futebol[11].id, futebol[14].id}
    noticias = [
        n.model_copy(update={"resumo_ticker": "Uma frase."}) if n.id in resumidas else n
        for n in dados.noticias
    ]
    repo = IMPLEMENTACOES[implementacao](replace(dados, noticias=noticias))
    ticker = await repo.noticias_ticker()
    assert {n.id for n in ticker} == {n.id for n in futebol[:8]} | resumidas
    datas = [n.publicada_em for n in ticker]
    assert datas == sorted(datas, reverse=True)
    assert [n.resumo_ticker for n in ticker].count("Uma frase.") == 2


@pytest.mark.parametrize(
    ("busca", "primeiro"),
    [
        ("Flamengo", "flamengo"),
        ("flamengo", "flamengo"),
        ("Galo", "atletico-mg"),
        ("atletico mg", "atletico-mg"),
        ("São Paulo", "sao-paulo"),
        ("Man City", "manchester-city"),
        ("Spurs", "tottenham-hotspur"),
        ("ARS", "arsenal"),
    ],
)
async def test_a_busca_de_time_acha_pelo_nome_sigla_e_apelido(
    repo: RepositorioFutebol, busca: str, primeiro: str
) -> None:
    achados = await repo.buscar_times(busca)
    assert achados and achados[0].id == primeiro


async def test_a_busca_de_time_traz_a_liga_atual_e_respeita_o_limite(
    repo: RepositorioFutebol,
) -> None:
    achados = await repo.buscar_times("Real", limite=2)
    assert len(achados) == 2
    assert all(t.liga_id in LIGAS for t in achados)
    assert await repo.buscar_times("time que não existe") == []
