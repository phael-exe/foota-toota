"""A busca de vídeos de futebol no YouTube (ADR 0014): o melhor vídeo para o assunto do chat.

A API é a dona da chamada externa: o MCP só lê a rota, e o agente só enxerga o MCP. A chave vai no
cabeçalho `X-Goog-Api-Key`, nunca na URL. A cota grátis é de 10.000 unidades por dia e cada busca
gasta ~101, então há cache e um orçamento de buscas por dia (na memória de cada instância). O texto
da busca vem da pergunta de alguém: não vai para o log.
"""

import asyncio
import html
import re
import time
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx2
import structlog

from soccer_hub_api.settings import Settings
from soccer_hub_domain.futebol import Partida, ResultadoVideo, TimeResumo, Video

logger = structlog.get_logger("soccer_hub_api.youtube")

# A cota da YouTube Data API zera à meia-noite do Pacífico: o orçamento conta o dia por ele.
PACIFICO = ZoneInfo("America/Los_Angeles")
# Cada chamada ao YouTube, e a busca inteira (duas chamadas): abaixo dos 10 s em que o MCP desiste
# da API (`apps/mcp/.../api.py`), para que a pessoa receba o motivo, e não um erro.
TEMPO_LIMITE_SEGUNDOS = 4.0
TEMPO_DA_BUSCA_SEGUNDOS = 8.0

CATEGORIA_ESPORTES = "17"
RESULTADOS_DA_BUSCA = 8
# Uma busca (100 unidades) mais a conferência dos candidatos (1).
CUSTO_DA_BUSCA = 101

# Fora disso não é o que a pessoa quer ver: Short, ao vivo e transmissão inteira.
DURACAO_MINIMA_S = 60
DURACAO_MAXIMA_S = 3600
JANELA_DO_JOGO = timedelta(days=10)
JANELA_RECENTE = timedelta(days=30)
# Quanto da busca precisa aparecer no título para o vídeo valer.
ACERTO_MINIMO = 0.6
# Palavras curtas só casam inteiras: "gol" não é começo de "golaço"; as longas aceitam o plural.
TAMANHO_PARA_PREFIXO = 5
# A sigla do time ("FLA") só vale com 3 letras ou mais.
TAMANHO_MINIMO_DA_SIGLA = 3

CACHE_DO_JOGO = timedelta(hours=6)
CACHE_DA_BUSCA = timedelta(hours=1)
# Um vídeo publicado depois ainda pode ser achado.
CACHE_DO_VAZIO = timedelta(minutes=30)
# Depois de um 403 ou 429 do Google (cota), a busca descansa um pouco.
DESCANSO_DO_LIMITE = timedelta(hours=1)
MAX_NO_CACHE = 500

PALAVRAS_DE_LIGACAO = frozenset(
    {"de", "da", "do", "das", "dos", "e", "o", "a", "os", "as", "em", "no", "na", "um", "uma"}
    | {"para", "por", "com", "sobre", "video", "videos", "futebol", "quero", "ver", "me", "mostra"}
)
BONUS = ("melhores momentos", "gols", "gol", "resumo", "highlights", "noticias", "noticia")
# Cada uma tira pontos do título, a não ser que a própria busca peça (quem pede "coletiva" recebe).
PENAS = (
    "react",
    "reacao",
    "ao vivo",
    "narracao",
    "jogo completo",
    "coletiva",
    "bastidores",
    "shorts",
)
DURACAO_ISO = re.compile(r"^P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")


def _normalizar(texto: str) -> str:
    """Minúsculas, sem acento e só com letras e números separados por espaço."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", sem_acento.lower()).strip()


def _tem_palavra(palavras: list[str], palavra: str) -> bool:
    """A palavra aparece (inteira, ou como começo da outra: "noticia" casa com "noticias")."""
    return any(
        p == palavra
        or (
            len(palavra) >= TAMANHO_PARA_PREFIXO
            and len(p) >= TAMANHO_PARA_PREFIXO
            and (p.startswith(palavra) or palavra.startswith(p))
        )
        for p in palavras
    )


def _tem_time(titulo: str, time_: TimeResumo) -> bool:
    nomes = {_normalizar(n) for n in (time_.nome, time_.nome_curto) if n}
    if time_.sigla and len(time_.sigla) >= TAMANHO_MINIMO_DA_SIGLA:
        nomes.add(_normalizar(time_.sigla))
    return any(n and f" {n} " in f" {titulo} " for n in nomes)


def pontuar(titulo: str, busca: str, partida: Partida | None = None) -> int | None:
    """A nota do título para a busca, ou `None` se ele não serve.

    Com a partida, os dois times precisam estar no título. Sem ela, ao menos 60% das palavras da
    busca. Palavras como "melhores momentos" somam; "react" e "ao vivo" tiram, a não ser que a
    busca peça.
    """
    t = _normalizar(titulo)
    palavras = t.split()
    pedida = _normalizar(busca)
    if partida is not None:
        if not (_tem_time(t, partida.mandante) and _tem_time(t, partida.visitante)):
            return None
        # Os dois times bastam; o bônus e a pena só ordenam os candidatos.
        nota = 2
    else:
        uteis = [p for p in pedida.split() if p not in PALAVRAS_DE_LIGACAO]
        if not uteis:
            return None
        achadas = sum(_tem_palavra(palavras, p) for p in uteis)
        if achadas / len(uteis) < ACERTO_MINIMO:
            return None
        nota = achadas * 2
    nota += sum(1 for b in BONUS if f" {b} " in f" {t} ")
    nota -= sum(3 for p in PENAS if f" {p} " in f" {t} " and p not in pedida)
    return nota if nota > 0 else None


def _segundos(duracao: str) -> int | None:
    casou = DURACAO_ISO.match(duracao or "")
    if not casou or not any(casou.groups()):
        return None
    dias, horas, minutos, segundos = (int(g or 0) for g in casou.groups())
    return ((dias * 24 + horas) * 60 + minutos) * 60 + segundos


def _rfc3339(momento: datetime) -> str:
    return momento.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class _Candidato:
    video: Video
    nota: int


class _Indisponivel(Exception):
    """O YouTube não respondeu, recusou a chave ou a cota acabou."""


class ClienteDoYoutube:
    def __init__(
        self,
        settings: Settings,
        transporte: httpx2.AsyncBaseTransport | None = None,
        relogio: Callable[[], datetime] | None = None,
    ) -> None:
        chave = settings.YOUTUBE_API_KEY
        self._limite = settings.YOUTUBE_BUSCAS_POR_DIA
        self._relogio = relogio or (lambda: datetime.now(UTC))
        # Sem proxy nem redirect do ambiente; a chave no cabeçalho, nunca na URL.
        self._http = httpx2.AsyncClient(
            base_url=settings.YOUTUBE_API_URL.rstrip("/"),
            headers={"X-Goog-Api-Key": chave.get_secret_value()} if chave else {},
            timeout=TEMPO_LIMITE_SEGUNDOS,
            trust_env=False,
            follow_redirects=False,
            transport=transporte,
        )
        self._ligado = chave is not None and self._limite > 0
        self._cache: dict[str, tuple[datetime, ResultadoVideo]] = {}
        self._dia: date | None = None
        self._buscas = 0
        self._descansa_ate: datetime | None = None
        # Uma trava por busca: o mesmo pedido repetido espera o primeiro e acha o cache pronto, e
        # um pedido diferente (ou já no cache) não entra na fila de ninguém.
        self._travas: dict[str, asyncio.Lock] = {}

    def _consumir(self, agora: datetime) -> bool:
        hoje = agora.astimezone(PACIFICO).date()
        if hoje != self._dia:
            self._dia, self._buscas = hoje, 0
        if self._buscas >= self._limite:
            return False
        self._buscas += 1
        return True

    def _guardar(
        self, chave: str, agora: datetime, resultado: ResultadoVideo, ttl: timedelta
    ) -> None:
        if len(self._cache) >= MAX_NO_CACHE:
            self._cache.pop(next(iter(self._cache)))
        self._cache[chave] = (agora + ttl, resultado)

    async def buscar(
        self, busca: str, partida: Partida | None = None, recentes: bool = False
    ) -> ResultadoVideo:
        """O melhor vídeo para a busca. Nunca lança: o chat explica o `motivo` à pessoa."""
        sem_video = ResultadoVideo(video=None, motivo="indisponivel")
        if not self._ligado:
            return sem_video
        chave = f"{_normalizar(busca)}|{partida.id if partida else ''}|{int(recentes)}"
        if guardado := self._do_cache(chave):
            return guardado
        trava = self._travas.setdefault(chave, asyncio.Lock())
        try:
            async with trava:
                # Quem esperou a trava acha o cache que o primeiro deixou.
                if guardado := self._do_cache(chave):
                    return guardado
                agora = self._relogio()
                if self._descansa_ate and agora < self._descansa_ate:
                    return sem_video
                if not self._consumir(agora):
                    logger.warning("busca de vídeo sem orçamento", limite=self._limite)
                    return sem_video
                return await self._buscar_e_guardar(chave, busca, partida, recentes, agora)
        finally:
            if not trava.locked():
                self._travas.pop(chave, None)

    def _do_cache(self, chave: str) -> ResultadoVideo | None:
        guardado = self._cache.get(chave)
        return guardado[1] if guardado and guardado[0] > self._relogio() else None

    async def _buscar_e_guardar(
        self, chave: str, busca: str, partida: Partida | None, recentes: bool, agora: datetime
    ) -> ResultadoVideo:
        sem_video = ResultadoVideo(video=None, motivo="indisponivel")
        inicio = time.monotonic()
        try:
            resultado = await asyncio.wait_for(
                self._procurar(busca, partida, recentes, agora), TEMPO_DA_BUSCA_SEGUNDOS
            )
        except _Indisponivel:
            return sem_video
        except TimeoutError:
            logger.warning("youtube demorou demais")
            return sem_video
        except (AttributeError, TypeError, KeyError, ValueError) as erro:
            # Uma resposta fora do formato esperado: o chat diz "indisponível", e não um erro.
            logger.warning("youtube respondeu fora do formato", erro=type(erro).__name__)
            return sem_video
        ttl = (
            CACHE_DO_VAZIO
            if resultado.video is None
            else CACHE_DO_JOGO
            if partida
            else CACHE_DA_BUSCA
        )
        self._guardar(chave, agora, resultado, ttl)
        logger.info(
            "busca de vídeo",
            achou=resultado.video is not None,
            com_jogo=partida is not None,
            duration_ms=round((time.monotonic() - inicio) * 1000),
        )
        return resultado

    async def _ler(self, caminho: str, params: dict[str, Any]) -> dict[str, Any]:
        try:
            resposta = await self._http.get(caminho, params=params)
        except httpx2.HTTPError:
            logger.warning("youtube fora do ar")
            raise _Indisponivel from None
        if resposta.status_code in (httpx2.codes.FORBIDDEN, httpx2.codes.TOO_MANY_REQUESTS):
            # Cota do dia ou chave recusada: descansa em vez de bater de novo a cada pergunta.
            self._descansa_ate = self._relogio() + DESCANSO_DO_LIMITE
            logger.warning("youtube recusou a busca", status=resposta.status_code)
            raise _Indisponivel
        if resposta.is_error:
            logger.warning("youtube respondeu erro", status=resposta.status_code)
            raise _Indisponivel
        try:
            return resposta.json()
        except ValueError:
            raise _Indisponivel from None

    async def _procurar(
        self, busca: str, partida: Partida | None, recentes: bool, agora: datetime
    ) -> ResultadoVideo:
        consulta = busca
        params: dict[str, Any] = {
            "part": "snippet",
            "type": "video",
            "videoCategoryId": CATEGORIA_ESPORTES,
            "videoEmbeddable": "true",
            "videoSyndicated": "true",
            "regionCode": "BR",
            "relevanceLanguage": "pt",
            "maxResults": RESULTADOS_DA_BUSCA,
        }
        if partida is not None:
            consulta = f"{partida.mandante.nome_curto} {partida.visitante.nome_curto} {busca}"
            params["publishedAfter"] = _rfc3339(partida.inicio)
            params["publishedBefore"] = _rfc3339(partida.inicio + JANELA_DO_JOGO)
        elif recentes:
            params["publishedAfter"] = _rfc3339(agora - JANELA_RECENTE)
        params["q"] = f"{consulta} futebol"

        achados = (await self._ler("/search", params)).get("items", [])
        ids = [i.get("id", {}).get("videoId") for i in achados]
        ids = [i for i in ids if isinstance(i, str)]
        if not ids:
            return ResultadoVideo(video=None, motivo="nao_encontrado")

        detalhes = await self._ler(
            "/videos", {"part": "snippet,contentDetails,status", "id": ",".join(ids)}
        )
        candidatos = [
            c for item in detalhes.get("items", []) if (c := self._candidato(item, busca, partida))
        ]
        if not candidatos:
            return ResultadoVideo(video=None, motivo="nao_encontrado")
        # O melhor; no empate, o primeiro que o YouTube mandou (a relevância dele).
        melhor = max(candidatos, key=lambda c: c.nota)
        return ResultadoVideo(video=melhor.video, motivo=None)

    @staticmethod
    def _candidato(item: dict[str, Any], busca: str, partida: Partida | None) -> _Candidato | None:
        """O vídeo confirmado (público, incorporável, não ao vivo, de duração normal) e sua nota."""
        status = item.get("status", {})
        snippet = item.get("snippet", {})
        duracao = _segundos(item.get("contentDetails", {}).get("duration", ""))
        if (
            not status.get("embeddable")
            or status.get("privacyStatus") != "public"
            or snippet.get("liveBroadcastContent", "none") != "none"
            or duracao is None
            or not DURACAO_MINIMA_S <= duracao <= DURACAO_MAXIMA_S
        ):
            return None
        titulo = html.unescape(snippet.get("title", "")).strip()
        nota = pontuar(titulo, busca, partida)
        if nota is None:
            return None
        try:
            publicado = datetime.fromisoformat(snippet["publishedAt"].replace("Z", "+00:00"))
            video_id = item["id"]
        except (KeyError, ValueError):
            return None
        video = Video(
            id=video_id,
            titulo=titulo,
            canal=html.unescape(snippet.get("channelTitle", "")).strip(),
            publicado_em=publicado,
            duracao_s=duracao,
            url=f"https://www.youtube.com/watch?v={video_id}",
        )
        return _Candidato(video=video, nota=nota)

    async def fechar(self) -> None:
        await self._http.aclose()
