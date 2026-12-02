"""As rotas de futebol: tudo o que as telas e, depois, o chat leem.

As rotas só falam com o `RepositorioFutebol`, nunca com a fonte. Datas que o usuário escolhe
(o dia dos jogos) são no horário de Brasília; o que sai tem o fuso explícito (UTC).
"""

from datetime import date, datetime, time, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Query, Request, status
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from soccer_hub_api.futebol.repositorio import FiltroPartidas, RepositorioFutebol
from soccer_hub_api.paths import API_PREFIX
from soccer_hub_domain.futebol import (
    CartaoPartida,
    Classificacao,
    Confronto,
    DetalhePartida,
    DetalheTime,
    Liga,
    Noticia,
    Partida,
    StatusPartida,
    Time,
    VersaoDados,
)

router = APIRouter(prefix=f"{API_PREFIX}/futebol", tags=["futebol"])

BRASILIA = ZoneInfo("America/Sao_Paulo")
LIMITE_PADRAO = 100
LIMITE_MAXIMO = 400


def _repo(request: Request) -> RepositorioFutebol:
    return request.app.state.futebol.atual()


def _nao_encontrado(o_que: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{o_que} não encontrado")


@router.get("/versao")
async def get_data_version(request: Request) -> VersaoDados:
    """A versão dos dados e o "agora" da plataforma (com a amostra, a hora da exportação)."""
    return await _repo(request).versao()


@router.get("/ligas")
async def list_leagues(request: Request) -> list[Liga]:
    return await _repo(request).ligas()


@router.get("/ligas/{liga_id}", responses={404: {"description": "Liga não encontrada"}})
async def get_league(request: Request, liga_id: str) -> Liga:
    liga = await _repo(request).liga(liga_id)
    if liga is None:
        raise _nao_encontrado("liga")
    return liga


@router.get(
    "/ligas/{liga_id}/classificacao",
    responses={404: {"description": "Liga ou temporada não encontrada"}},
)
async def get_standings(
    request: Request, liga_id: str, temporada: int | None = None
) -> Classificacao:
    """A oficial, se a fonte tiver; senão, calculada dos jogos (`oficial: false`)."""
    tabela = await _repo(request).classificacao(liga_id, temporada)
    if tabela is None:
        raise _nao_encontrado("classificação")
    return tabela


class ConsultaJogos(BaseModel):
    """Os filtros da lista de jogos. `data` é um dia no horário de Brasília."""

    model_config = ConfigDict(extra="forbid")

    liga: str | None = None
    time: str | None = None
    temporada: int | None = None
    rodada: int | None = None
    status: StatusPartida | None = None
    data: date | None = None
    dias: int = Field(default=1, ge=1, le=31, description="Quantos dias a partir de `data`")
    de: AwareDatetime | None = None
    ate: AwareDatetime | None = None
    recentes: bool = Field(default=False, description="Do mais recente ao mais antigo")
    limite: int = Field(default=LIMITE_PADRAO, ge=1, le=LIMITE_MAXIMO)


def _filtro(consulta: ConsultaJogos) -> FiltroPartidas:
    de, ate = consulta.de, consulta.ate
    if consulta.data is not None:
        de = datetime.combine(consulta.data, time.min, BRASILIA)
        ate = de + timedelta(days=consulta.dias)
    return FiltroPartidas(
        liga_id=consulta.liga,
        time_id=consulta.time,
        temporada=consulta.temporada,
        rodada=consulta.rodada,
        status=consulta.status,
        de=de,
        ate=ate,
        limite=consulta.limite,
        mais_recentes_primeiro=consulta.recentes,
    )


@router.get("/jogos")
async def list_matches(
    request: Request, consulta: Annotated[ConsultaJogos, Query()]
) -> list[Partida]:
    return await _repo(request).partidas(_filtro(consulta))


@router.get("/cartoes")
async def list_match_cards(
    request: Request, consulta: Annotated[ConsultaJogos, Query()]
) -> list[CartaoPartida]:
    """Os mesmos jogos de `/jogos`, com a forma dos dois times antes de cada um."""
    return await _repo(request).cartoes(_filtro(consulta))


@router.get(
    "/jogos/{liga_id}/{dia}/{confronto}", responses={404: {"description": "Jogo não encontrado"}}
)
async def get_match(request: Request, liga_id: str, dia: date, confronto: str) -> DetalhePartida:
    """O jogo com os blocos que existirem (cada bloco ausente vem vazio ou nulo)."""
    detalhe = await _repo(request).partida(f"{liga_id}/{dia.isoformat()}/{confronto}")
    if detalhe is None:
        raise _nao_encontrado("jogo")
    return detalhe


@router.get("/times/{time_id}", responses={404: {"description": "Time não encontrado"}})
async def get_team(request: Request, time_id: str) -> DetalheTime:
    detalhe = await _repo(request).time(time_id)
    if detalhe is None:
        raise _nao_encontrado("time")
    return detalhe


@router.get("/times")
async def search_teams(
    request: Request,
    busca: Annotated[str, Query(min_length=2, max_length=60, description="Nome, sigla ou apelido")],
    limite: Annotated[int, Query(ge=1, le=20)] = 10,
) -> list[Time]:
    """Os times pelo nome, o nome curto, a sigla ou um apelido ("Galo", "Spurs")."""
    return await _repo(request).buscar_times(busca, limite)


@router.get("/ligas/{liga_id}/times", responses={404: {"description": "Liga não encontrada"}})
async def list_teams(request: Request, liga_id: str) -> list[Time]:
    if await _repo(request).liga(liga_id) is None:
        raise _nao_encontrado("liga")
    return await _repo(request).times(liga_id)


@router.get("/confronto", responses={404: {"description": "Time não encontrado"}})
async def get_head_to_head(
    request: Request,
    a: str,
    b: str,
    limite: Annotated[int, Query(ge=1, le=20)] = 5,
) -> Confronto:
    confronto = await _repo(request).confronto(a, b, limite)
    if confronto is None:
        raise _nao_encontrado("time")
    return confronto


@router.get("/times/{time_id}/noticias", responses={404: {"description": "Time não encontrado"}})
async def list_team_news(
    request: Request, time_id: str, limite: Annotated[int, Query(ge=1, le=100)] = 20
) -> list[Noticia]:
    """As notícias de futebol que citam o time, pelo nome ou por um apelido."""
    noticias = await _repo(request).noticias_do_time(time_id, limite)
    if noticias is None:
        raise _nao_encontrado("time")
    return noticias


@router.get("/noticias/ticker")
async def list_ticker_news(
    request: Request,
    limite: Annotated[int, Query(ge=1, le=20)] = 10,
    time_id: Annotated[str | None, Query(description="As notícias deste time vêm antes")] = None,
) -> list[Noticia]:
    """As notícias de futebol da faixa no rodapé: as do time primeiro, e as gerais completam.

    Sem `resumo_ticker`, a faixa mostra o título. Um `time_id` que não existe não é erro: vêm só
    as gerais.
    """
    return await _repo(request).noticias_ticker(time_id, limite)


@router.get("/noticias")
async def list_news(
    request: Request,
    idioma: str | None = None,
    limite: Annotated[int, Query(ge=1, le=100)] = 20,
    futebol: Annotated[bool | None, Query(description="Só as de futebol, ou só as outras")] = None,
) -> list[Noticia]:
    return await _repo(request).noticias(idioma, limite, futebol=futebol)
