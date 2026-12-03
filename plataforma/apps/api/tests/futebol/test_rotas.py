"""As rotas de futebol, de ponta a ponta pelo app, sobre a amostra (sem banco)."""

from collections.abc import AsyncIterator
from datetime import UTC, date, datetime

import pytest
from httpx import AsyncClient

from soccer_hub_api.futebol.rotas import ConsultaJogos, _filtro
from soccer_hub_api.main import create_app
from tests.conftest import running, settings_for

pytestmark = pytest.mark.anyio

# As rotas de futebol não usam o banco: a porta recusada mostra que não dependem dele.
SEM_BANCO = "postgresql+psycopg://u:p@127.0.0.1:1/soccer_hub_test"


@pytest.fixture
async def api() -> AsyncIterator[AsyncClient]:
    async with running(create_app(settings_for(SEM_BANCO))) as http:
        yield http


async def test_versao_dos_dados(api: AsyncClient) -> None:
    resposta = await api.get("/api/futebol/versao")
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["amostra"] is True
    assert corpo["versao"] == "20261130T092435Z"
    assert corpo["agora"].startswith("2026-11-30T09:24:35")


async def test_ligas_e_liga(api: AsyncClient) -> None:
    ligas = (await api.get("/api/futebol/ligas")).json()
    # Todas as do bucket, na ordem do ligas.toml.
    assert [liga["id"] for liga in ligas] == [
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
    ]
    epl = (await api.get("/api/futebol/ligas/epl")).json()
    assert epl["temporada_atual"] == {"ano": 2026, "rotulo": "2026/27"}
    assert (await api.get("/api/futebol/ligas/nao-existe")).status_code == 404


async def test_classificacao(api: AsyncClient) -> None:
    atual = (await api.get("/api/futebol/ligas/brasileirao_serie_a/classificacao")).json()
    assert atual["oficial"] is True and len(atual["linhas"]) == 20
    calculada = await api.get("/api/futebol/ligas/scottish_premiership/classificacao")
    assert calculada.json()["oficial"] is False
    anterior = await api.get("/api/futebol/ligas/epl/classificacao", params={"temporada": 2025})
    assert anterior.json()["temporada"] == {"ano": 2025, "rotulo": "2025/26"}
    assert (
        await api.get("/api/futebol/ligas/epl/classificacao", params={"temporada": 1999})
    ).status_code == 404


def test_o_dia_e_o_de_brasilia() -> None:
    # O dia de Brasília vai das 03:00 UTC às 03:00 UTC do dia seguinte.
    filtro = _filtro(ConsultaJogos(data=date(2026, 10, 19), dias=2))
    assert filtro.de == datetime(2026, 10, 19, 3, tzinfo=UTC)
    assert filtro.ate == datetime(2026, 10, 21, 3, tzinfo=UTC)


async def test_jogos_do_dia(api: AsyncClient) -> None:
    jogos = (await api.get("/api/futebol/jogos", params={"data": "2026-10-19"})).json()
    assert jogos
    assert all("2026-10-19T03:00" <= j["inicio"] < "2026-10-20T03:00" for j in jogos)


@pytest.mark.parametrize("de", ["2026-10-01", "2026-10-01T00:00:00"])
async def test_instante_sem_fuso_e_recusado(api: AsyncClient, de: str) -> None:
    assert (await api.get("/api/futebol/jogos", params={"de": de})).status_code == 422


async def test_filtros_dos_jogos(api: AsyncClient) -> None:
    rodada = await api.get(
        "/api/futebol/jogos", params={"liga": "epl", "temporada": 2025, "rodada": 10}
    )
    assert len(rodada.json()) == 10
    ultimos = await api.get(
        "/api/futebol/jogos",
        params={"time": "arsenal", "status": "encerrada", "recentes": "true", "limite": 3},
    )
    corpo = ultimos.json()
    assert len(corpo) == 3 and all(j["status"] == "encerrada" for j in corpo)
    assert corpo[0]["inicio"] > corpo[-1]["inicio"]
    assert (await api.get("/api/futebol/jogos", params={"limite": 0})).status_code == 422
    assert (await api.get("/api/futebol/jogos", params={"status": "in_play"})).status_code == 422
    assert (await api.get("/api/futebol/jogos", params={"status": "ao_vivo"})).status_code == 200


async def test_jogo_pela_chave(api: AsyncClient) -> None:
    jogo = (
        await api.get("/api/futebol/jogos", params={"liga": "epl", "temporada": 2025, "limite": 1})
    ).json()[0]
    detalhe = await api.get(f"/api/futebol/jogos/{jogo['id']}")
    assert detalhe.status_code == 200
    assert detalhe.json()["partida"]["id"] == jogo["id"]
    assert (await api.get("/api/futebol/jogos/epl/2026-01-01/a-x-b")).status_code == 404


async def test_time_confronto_e_noticias(api: AsyncClient) -> None:
    time = (await api.get("/api/futebol/times/arsenal")).json()
    assert time["time"]["nome"] == "Arsenal"
    assert (await api.get("/api/futebol/times/nao-existe")).status_code == 404
    confronto = await api.get("/api/futebol/confronto", params={"a": "celtic", "b": "rangers"})
    assert len(confronto.json()["partidas"]) == 5
    noticias = await api.get("/api/futebol/noticias", params={"idioma": "pt-BR", "limite": 5})
    assert len(noticias.json()) == 5


async def test_noticias_do_time(api: AsyncClient) -> None:
    resposta = await api.get("/api/futebol/times/flamengo/noticias")
    assert resposta.status_code == 200
    assert all("Flamengo" in n["titulo"] or "Mengão" in n["titulo"] for n in resposta.json())
    assert (await api.get("/api/futebol/times/ninguem/noticias")).status_code == 404


async def test_noticias_do_ticker(api: AsyncClient) -> None:
    gerais = (await api.get("/api/futebol/noticias/ticker")).json()
    assert len(gerais) == 10
    assert all("resumo_ticker" in n and n["futebol"] for n in gerais)
    com_time = (
        await api.get("/api/futebol/noticias/ticker", params={"time_id": "flamengo"})
    ).json()
    assert "Flamengo" in com_time[0]["titulo"] or "Mengão" in com_time[0]["titulo"]
    assert len({n["id"] for n in com_time}) == len(com_time) == 10
    # O time que não existe não é erro: vêm as gerais.
    sem_time = await api.get("/api/futebol/noticias/ticker", params={"time_id": "ninguem"})
    assert sem_time.status_code == 200
    assert sem_time.json() == gerais
    limitado = await api.get("/api/futebol/noticias/ticker", params={"limite": 3})
    assert len(limitado.json()) == 3
    assert (await api.get("/api/futebol/noticias/ticker", params={"limite": 21})).status_code == 422


async def test_busca_de_time(api: AsyncClient) -> None:
    achados = (await api.get("/api/futebol/times", params={"busca": "Verdão"})).json()
    assert achados[0]["id"] == "palmeiras"
    assert (await api.get("/api/futebol/times", params={"busca": "x"})).status_code == 422
