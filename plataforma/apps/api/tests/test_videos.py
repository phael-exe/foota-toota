"""A rota dos vídeos (ADR 0014): a API de verdade, com a amostra de jogos e um YouTube falso."""

from collections.abc import AsyncIterator

import httpx2
import pytest
from httpx import AsyncClient

from soccer_hub_api.main import create_app

from .conftest import API_DIR, running, settings_for
from .test_youtube import CHAVE, SEM_BANCO, YoutubeFalso, _video

pytestmark = pytest.mark.anyio

# As rotas de futebol não usam o banco: a porta recusada mostra que a de vídeos também não.
AMOSTRA = str(API_DIR / "amostra")


async def _api(youtube: YoutubeFalso, **ambiente: str) -> AsyncIterator[AsyncClient]:
    settings = settings_for(SEM_BANCO, FUTEBOL_FONTE=AMOSTRA, **ambiente)
    app = create_app(settings, transporte_do_youtube=httpx2.MockTransport(youtube))
    async with running(app) as http:
        yield http


@pytest.fixture
async def youtube() -> YoutubeFalso:
    return YoutubeFalso([_video("bbbbbbbbbbb", "Notícias do Flamengo hoje")])


@pytest.fixture
async def api(youtube: YoutubeFalso) -> AsyncIterator[AsyncClient]:
    async for http in _api(youtube, YOUTUBE_API_KEY=CHAVE):
        yield http


async def _jogo(api: AsyncClient, status: str) -> dict:
    resposta = await api.get("/api/futebol/jogos", params={"status": status, "limite": 1})
    assert resposta.status_code == 200
    return resposta.json()[0]


async def test_busca_livre_devolve_o_video(api: AsyncClient) -> None:
    resposta = await api.get("/api/futebol/videos", params={"busca": "Flamengo notícias"})

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["motivo"] is None
    assert corpo["video"]["id"] == "bbbbbbbbbbb"
    assert corpo["video"]["url"] == "https://www.youtube.com/watch?v=bbbbbbbbbbb"


async def test_busca_de_assunto_sem_relacao_nao_acha_nada(api: AsyncClient) -> None:
    resposta = await api.get("/api/futebol/videos", params={"busca": "receita de bolo de cenoura"})
    assert resposta.json() == {"video": None, "motivo": "nao_encontrado"}


async def test_jogo_agendado_ainda_nao_tem_melhores_momentos(
    api: AsyncClient, youtube: YoutubeFalso
) -> None:
    agendado = await _jogo(api, "agendada")
    resposta = await api.get(
        "/api/futebol/videos", params={"busca": "melhores momentos", "jogo": agendado["id"]}
    )
    assert resposta.json() == {"video": None, "motivo": "jogo_nao_encerrado"}
    # Nem chegou a procurar: não gasta cota com o que ainda não aconteceu.
    assert youtube.pedidos == []


async def test_jogo_encerrado_busca_com_os_dois_times(
    api: AsyncClient, youtube: YoutubeFalso
) -> None:
    encerrado = await _jogo(api, "encerrada")
    mandante = encerrado["mandante"]["nome_curto"]
    visitante = encerrado["visitante"]["nome_curto"]
    youtube.videos = [_video("ccccccccccc", f"{mandante} x {visitante} | MELHORES MOMENTOS")]

    resposta = await api.get(
        "/api/futebol/videos", params={"busca": "melhores momentos", "jogo": encerrado["id"]}
    )

    assert resposta.status_code == 200
    assert resposta.json()["video"]["id"] == "ccccccccccc"
    busca = next(p for p in youtube.pedidos if p.url.path.endswith("/search")).url.params
    assert mandante in busca["q"]
    assert visitante in busca["q"]


async def test_jogo_inexistente_e_404(api: AsyncClient) -> None:
    resposta = await api.get(
        "/api/futebol/videos",
        params={"busca": "melhores momentos", "jogo": "epl/2020-01-01/nao-x-existe"},
    )
    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "jogo não encontrado"


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"busca": "ab"},
        {"busca": "a" * 81},
        {"busca": "   x   "},
        {"busca": "Flamengo", "extra": "1"},
    ],
)
async def test_parametro_invalido_e_422(api: AsyncClient, params: dict[str, str]) -> None:
    resposta = await api.get("/api/futebol/videos", params=params)
    assert resposta.status_code == 422


async def test_sem_a_chave_a_rota_responde_indisponivel_e_nao_chama_o_youtube(
    youtube: YoutubeFalso,
) -> None:
    async for http in _api(youtube):
        resposta = await http.get("/api/futebol/videos", params={"busca": "Flamengo notícias"})
        assert resposta.status_code == 200
        assert resposta.json() == {"video": None, "motivo": "indisponivel"}
    assert youtube.pedidos == []
