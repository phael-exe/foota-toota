"""A busca de vídeos no YouTube (ADR 0014), contra um YouTube falso: sem rede e sem cota."""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx2
import pytest
from structlog.testing import capture_logs

from soccer_hub_api import youtube as modulo_youtube
from soccer_hub_api.youtube import (
    CACHE_DO_VAZIO,
    DESCANSO_DO_LIMITE,
    ClienteDoYoutube,
    pontuar,
)
from soccer_hub_domain.futebol import Partida, TimeResumo

from .conftest import settings_for

pytestmark = pytest.mark.anyio

CHAVE = "AIzaChaveDeTeste0123456789abcdefghijkl"
SEM_BANCO = "postgresql+psycopg://u:p@127.0.0.1:1/soccer_hub_test"
INICIO = datetime(2026, 10, 18, 21, 0, tzinfo=UTC)


def _time(nome: str, curto: str, sigla: str) -> TimeResumo:
    return TimeResumo(id=curto.lower(), nome=nome, nome_curto=curto, sigla=sigla, escudo_url=None)


def _partida() -> Partida:
    return Partida(
        id="brasileirao_serie_a/2026-10-18/corinthians-x-bahia",
        liga_id="brasileirao_serie_a",
        temporada=2026,
        rodada=30,
        inicio=INICIO,
        status="encerrada",
        mandante=_time("Corinthians", "Corinthians", "COR"),
        visitante=_time("Bahia", "Bahia", "BAH"),
        placar=None,
        intervalo=None,
        publico=None,
        predicao=None,
    )


def _video(video_id: str, titulo: str, **extra: Any) -> dict[str, Any]:
    return {
        "id": video_id,
        "titulo": titulo,
        "canal": "Canal de Teste",
        "duracao": "PT8M30S",
        "embeddable": True,
        "privacidade": "public",
        "ao_vivo": "none",
        **extra,
    }


class YoutubeFalso:
    """As duas rotas que o cliente usa (`/search` e `/videos`), com os vídeos que o teste põe."""

    def __init__(self, videos: list[dict[str, Any]], *, status_busca: int = 200) -> None:
        self.videos = videos
        self.status_busca = status_busca
        self.pedidos: list[httpx2.Request] = []

    @property
    def buscas(self) -> int:
        return sum(1 for p in self.pedidos if p.url.path.endswith("/search"))

    def __call__(self, pedido: httpx2.Request) -> httpx2.Response:
        self.pedidos.append(pedido)
        if pedido.url.path.endswith("/search"):
            if self.status_busca != httpx2.codes.OK:
                return httpx2.Response(
                    self.status_busca, json={"error": {"code": self.status_busca}}
                )
            itens = [{"id": {"videoId": v["id"]}} for v in self.videos]
            return httpx2.Response(200, json={"items": itens})
        ids = pedido.url.params["id"].split(",")
        itens = [
            {
                "id": v["id"],
                "snippet": {
                    "title": v["titulo"],
                    "channelTitle": v["canal"],
                    "publishedAt": "2026-10-19T03:00:00Z",
                    "liveBroadcastContent": v["ao_vivo"],
                },
                "contentDetails": {"duration": v["duracao"]},
                "status": {"embeddable": v["embeddable"], "privacyStatus": v["privacidade"]},
            }
            for v in self.videos
            if v["id"] in ids
        ]
        return httpx2.Response(200, json={"items": itens})


class Relogio:
    def __init__(self) -> None:
        self.agora = datetime(2026, 11, 16, 15, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.agora

    def passar(self, tempo: timedelta) -> None:
        self.agora += tempo


def _cliente(
    youtube: YoutubeFalso, relogio: Relogio | None = None, **ambiente: str
) -> ClienteDoYoutube:
    padrao = {"YOUTUBE_API_KEY": CHAVE}
    settings = settings_for(SEM_BANCO, **{**padrao, **ambiente})
    return ClienteDoYoutube(settings, httpx2.MockTransport(youtube), relogio or Relogio())


# --- a escolha do melhor título -------------------------------------------------------------------


def test_com_o_jogo_os_dois_times_precisam_estar_no_titulo() -> None:
    partida = _partida()
    assert pontuar("Corinthians x Bahia | MELHORES MOMENTOS", "melhores momentos", partida)
    assert pontuar("Corinthians x Santos | MELHORES MOMENTOS", "melhores momentos", partida) is None
    assert pontuar("Bahia 0 x 2 Corinthians | GOLS", "melhores momentos", partida)


def test_sem_o_jogo_a_busca_precisa_aparecer_no_titulo() -> None:
    assert pontuar("Notícias do Flamengo hoje", "Flamengo notícias")
    # 2 de 3 palavras úteis ainda passam (60%); 1 de 3 não.
    assert pontuar("Flamengo hoje: tudo sobre o time", "Flamengo notícias hoje")
    assert pontuar("Palmeiras vence o clássico", "Flamengo notícias hoje") is None


def test_palavras_de_ligacao_nao_contam() -> None:
    assert pontuar("Bayern de Munique goleia", "Bayern de Munique") is not None
    assert pontuar("Qualquer coisa", "vídeo de futebol") is None


def test_react_e_ao_vivo_perdem_pontos() -> None:
    boa = pontuar("Flamengo: melhores momentos", "Flamengo melhores momentos")
    react = pontuar("REAÇÃO ao Flamengo: melhores momentos", "Flamengo melhores momentos")
    assert boa is not None
    assert react is None or react < boa


def test_quem_pede_coletiva_recebe_coletiva() -> None:
    assert pontuar("Coletiva do técnico do Flamengo", "Flamengo coletiva")
    assert pontuar("Coletiva do técnico do Flamengo", "Flamengo notícias") is None


def test_o_acento_e_a_caixa_nao_atrapalham() -> None:
    assert pontuar("ATLÉTICO-MG vence! Notícias", "atletico mg noticias")


# --- a busca --------------------------------------------------------------------------------------


async def test_acha_o_melhor_e_monta_o_video() -> None:
    youtube = YoutubeFalso(
        [
            _video("aaaaaaaaaaa", "Corinthians x Bahia | PRÉ-JOGO ao vivo"),
            _video("bbbbbbbbbbb", "Corinthians &amp; Bahia | MELHORES MOMENTOS"),
        ]
    )
    resultado = await _cliente(youtube).buscar("melhores momentos", _partida())

    assert resultado.motivo is None
    assert resultado.video is not None
    assert resultado.video.id == "bbbbbbbbbbb"
    # O YouTube manda o título escapado em HTML.
    assert resultado.video.titulo == "Corinthians & Bahia | MELHORES MOMENTOS"
    assert resultado.video.url == "https://www.youtube.com/watch?v=bbbbbbbbbbb"
    assert resultado.video.duracao_s == 8 * 60 + 30


async def test_a_busca_pede_esportes_incorporavel_e_a_janela_do_jogo() -> None:
    youtube = YoutubeFalso([_video("bbbbbbbbbbb", "Corinthians x Bahia | MELHORES MOMENTOS")])
    await _cliente(youtube).buscar("melhores momentos", _partida())

    busca = next(p for p in youtube.pedidos if p.url.path.endswith("/search")).url.params
    assert busca["videoCategoryId"] == "17"
    assert busca["videoEmbeddable"] == "true"
    assert busca["publishedAfter"] == "2026-10-18T21:00:00Z"
    assert busca["publishedBefore"] == "2026-10-28T21:00:00Z"
    assert "Corinthians" in busca["q"]
    assert "Bahia" in busca["q"]


async def test_recentes_limita_aos_ultimos_30_dias() -> None:
    youtube = YoutubeFalso([_video("bbbbbbbbbbb", "Notícias do Flamengo hoje")])
    await _cliente(youtube).buscar("Flamengo notícias", recentes=True)
    busca = next(p for p in youtube.pedidos if p.url.path.endswith("/search")).url.params
    assert busca["publishedAfter"] == "2026-10-17T15:00:00Z"
    assert "publishedBefore" not in busca


@pytest.mark.parametrize(
    "ruim",
    [
        {"embeddable": False},
        {"privacidade": "unlisted"},
        {"ao_vivo": "live"},
        {"duracao": "PT45S"},
        {"duracao": "PT2H10M"},
        {"duracao": "P0D"},
    ],
)
async def test_so_vale_video_publico_incorporavel_e_de_duracao_normal(ruim: dict) -> None:
    youtube = YoutubeFalso([_video("bbbbbbbbbbb", "Flamengo: notícias do dia", **ruim)])
    resultado = await _cliente(youtube).buscar("Flamengo notícias")
    assert (resultado.video, resultado.motivo) == (None, "nao_encontrado")


async def test_sem_resultado_no_youtube() -> None:
    resultado = await _cliente(YoutubeFalso([])).buscar("Flamengo notícias")
    assert (resultado.video, resultado.motivo) == (None, "nao_encontrado")


# --- o cache e o orçamento ------------------------------------------------------------------------


async def test_o_mesmo_pedido_vem_do_cache_e_nao_gasta_cota() -> None:
    youtube = YoutubeFalso([_video("bbbbbbbbbbb", "Notícias do Flamengo hoje")])
    cliente = _cliente(youtube)

    primeiro = await cliente.buscar("Flamengo notícias")
    segundo = await cliente.buscar("  FLAMENGO   Notícias ")

    assert primeiro == segundo
    assert youtube.buscas == 1


async def test_quem_nao_achou_tenta_de_novo_depois_de_30_minutos() -> None:
    relogio = Relogio()
    youtube = YoutubeFalso([])
    cliente = _cliente(youtube, relogio)

    await cliente.buscar("Flamengo notícias")
    await cliente.buscar("Flamengo notícias")
    assert youtube.buscas == 1

    relogio.passar(CACHE_DO_VAZIO + timedelta(minutes=1))
    await cliente.buscar("Flamengo notícias")
    assert youtube.buscas == 2


async def test_o_orcamento_do_dia_para_as_buscas_novas() -> None:
    relogio = Relogio()
    youtube = YoutubeFalso([_video("bbbbbbbbbbb", "Notícias de tudo hoje")])
    cliente = _cliente(youtube, relogio, YOUTUBE_BUSCAS_POR_DIA="2")

    await cliente.buscar("notícias do Flamengo")
    await cliente.buscar("notícias do Santos")
    assert youtube.buscas == 2

    estourou = await cliente.buscar("notícias do Bahia")
    assert (estourou.video, estourou.motivo) == (None, "indisponivel")
    assert youtube.buscas == 2

    # No dia seguinte (o da cota do Google), o orçamento volta.
    relogio.passar(timedelta(days=1))
    await cliente.buscar("notícias do Bahia")
    assert youtube.buscas == 3


async def test_cota_estourada_no_google_vira_indisponivel_e_descansa() -> None:
    relogio = Relogio()
    youtube = YoutubeFalso([], status_busca=403)
    cliente = _cliente(youtube, relogio)

    resultado = await cliente.buscar("Flamengo notícias")
    assert (resultado.video, resultado.motivo) == (None, "indisponivel")
    assert youtube.buscas == 1

    # Descansa: outra pergunta não bate no Google de novo.
    await cliente.buscar("Santos notícias")
    assert youtube.buscas == 1

    relogio.passar(DESCANSO_DO_LIMITE + timedelta(minutes=1))
    await cliente.buscar("Santos notícias")
    assert youtube.buscas == 2


async def test_youtube_fora_do_ar_vira_indisponivel() -> None:
    def cai(_pedido: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("sem rede")

    settings = settings_for(SEM_BANCO, YOUTUBE_API_KEY=CHAVE)
    cliente = ClienteDoYoutube(settings, httpx2.MockTransport(cai), Relogio())
    resultado = await cliente.buscar("Flamengo notícias")
    assert (resultado.video, resultado.motivo) == (None, "indisponivel")


async def test_sem_a_chave_ou_com_o_orcamento_zero_nem_chama_o_youtube() -> None:
    youtube = YoutubeFalso([_video("bbbbbbbbbbb", "Notícias do Flamengo hoje")])
    sem_chave = ClienteDoYoutube(settings_for(SEM_BANCO), httpx2.MockTransport(youtube), Relogio())
    zerado = _cliente(youtube, YOUTUBE_BUSCAS_POR_DIA="0")

    for cliente in (sem_chave, zerado):
        resultado = await cliente.buscar("Flamengo notícias")
        assert (resultado.video, resultado.motivo) == (None, "indisponivel")
    assert youtube.pedidos == []


# --- o segredo e a privacidade --------------------------------------------------------------------


async def test_a_chave_vai_no_cabecalho_e_nunca_na_url() -> None:
    youtube = YoutubeFalso([_video("bbbbbbbbbbb", "Notícias do Flamengo hoje")])
    await _cliente(youtube).buscar("Flamengo notícias")

    assert youtube.pedidos
    for pedido in youtube.pedidos:
        assert pedido.headers["x-goog-api-key"] == CHAVE
        assert CHAVE not in str(pedido.url)


async def test_o_log_nao_leva_a_chave_nem_o_que_a_pessoa_buscou() -> None:
    youtube = YoutubeFalso([_video("bbbbbbbbbbb", "Notícias do Flamengo hoje")])
    with capture_logs() as logs:
        await _cliente(youtube).buscar("Flamengo notícias segredinho")
        await _cliente(YoutubeFalso([], status_busca=403)).buscar("Santos outro segredinho")

    texto = str(logs)
    assert logs
    assert CHAVE not in texto
    assert "segredinho" not in texto


def test_com_o_jogo_os_dois_times_bastam_mesmo_sem_palavra_de_bonus() -> None:
    assert pontuar("Corinthians 2 x 0 Bahia | Brasileirão 2026", "melhores momentos", _partida())


async def test_o_dia_do_orcamento_e_o_da_cota_do_google_no_pacifico() -> None:
    relogio = Relogio()  # 16/11, 15h UTC: 7h no Pacífico
    youtube = YoutubeFalso([_video("bbbbbbbbbbb", "Notícias de tudo hoje")])
    cliente = _cliente(youtube, relogio, YOUTUBE_BUSCAS_POR_DIA="1")
    await cliente.buscar("notícias do Flamengo")

    # 17/11, 3h UTC: já é o dia 17 em Brasília, mas ainda o 16 no Pacífico.
    relogio.agora = datetime(2026, 11, 17, 3, 0, tzinfo=UTC)
    assert (await cliente.buscar("notícias do Santos")).motivo == "indisponivel"
    assert youtube.buscas == 1

    # 17/11, 9h UTC: 1h do dia 17 no Pacífico, e a cota do Google zerou.
    relogio.agora = datetime(2026, 11, 17, 9, 0, tzinfo=UTC)
    await cliente.buscar("notícias do Santos")
    assert youtube.buscas == 2


async def test_uma_busca_lenta_nao_segura_a_que_ja_esta_no_cache() -> None:
    rapido = YoutubeFalso([_video("bbbbbbbbbbb", "Notícias do Flamengo hoje")])

    async def youtube(pedido: httpx2.Request) -> httpx2.Response:
        if "Palmeiras" in str(pedido.url):
            await asyncio.sleep(2)
        return rapido(pedido)

    settings = settings_for(SEM_BANCO, YOUTUBE_API_KEY=CHAVE)
    cliente = ClienteDoYoutube(settings, httpx2.MockTransport(youtube), Relogio())
    await cliente.buscar("Flamengo notícias")

    lenta = asyncio.create_task(cliente.buscar("Palmeiras notícias"))
    await asyncio.sleep(0.05)
    guardada = await asyncio.wait_for(cliente.buscar("Flamengo notícias"), 0.5)
    assert guardada.video is not None
    lenta.cancel()


async def test_o_mesmo_pedido_ao_mesmo_tempo_busca_uma_vez_so() -> None:
    rapido = YoutubeFalso([_video("bbbbbbbbbbb", "Notícias do Flamengo hoje")])

    async def youtube(pedido: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(0.05)
        return rapido(pedido)

    settings = settings_for(SEM_BANCO, YOUTUBE_API_KEY=CHAVE)
    cliente = ClienteDoYoutube(settings, httpx2.MockTransport(youtube), Relogio())
    primeiro, segundo = await asyncio.gather(
        cliente.buscar("Flamengo notícias"), cliente.buscar("Flamengo notícias")
    )
    assert primeiro == segundo
    assert rapido.buscas == 1


async def test_a_busca_que_passa_do_prazo_vira_indisponivel(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(modulo_youtube, "TEMPO_DA_BUSCA_SEGUNDOS", 0.1)

    async def lento(_pedido: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(2)
        return httpx2.Response(200, json={"items": []})

    settings = settings_for(SEM_BANCO, YOUTUBE_API_KEY=CHAVE)
    cliente = ClienteDoYoutube(settings, httpx2.MockTransport(lento), Relogio())
    resultado = await asyncio.wait_for(cliente.buscar("Flamengo notícias"), 1)
    assert (resultado.video, resultado.motivo) == (None, "indisponivel")


async def test_resposta_fora_do_formato_vira_indisponivel_e_nao_erro() -> None:
    def estranho(pedido: httpx2.Request) -> httpx2.Response:
        if pedido.url.path.endswith("/search"):
            return httpx2.Response(200, json={"items": [{"id": {"videoId": "bbbbbbbbbbb"}}]})
        item = {"id": "bbbbbbbbbbb", "status": None, "snippet": None, "contentDetails": None}
        return httpx2.Response(200, json={"items": [item]})

    settings = settings_for(SEM_BANCO, YOUTUBE_API_KEY=CHAVE)
    cliente = ClienteDoYoutube(settings, httpx2.MockTransport(estranho), Relogio())
    resultado = await cliente.buscar("Flamengo notícias")
    assert (resultado.video, resultado.motivo) == (None, "indisponivel")
