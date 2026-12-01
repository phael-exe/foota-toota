"""A conta de quem está logado: hoje, o time do coração."""

from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import update

from soccer_hub_api.auth import CurrentUser, exigir_a_mesma_origem
from soccer_hub_api.futebol.normalizar import resumo_do_time
from soccer_hub_api.models import User
from soccer_hub_api.paths import API_PREFIX
from soccer_hub_domain.futebol import TimeResumo

logger = structlog.get_logger("soccer_hub_api.conta")

router = APIRouter(
    prefix=f"{API_PREFIX}/conta",
    tags=["conta"],
    dependencies=[Depends(exigir_a_mesma_origem)],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "Não autenticado"},
        status.HTTP_403_FORBIDDEN: {"description": "Origem não permitida"},
    },
)


class EscolhaDoTime(BaseModel):
    time_id: Annotated[str, Field(min_length=1, max_length=120)]


async def _gravar(request: Request, user: User, time_id: str | None) -> None:
    async with request.app.state.sessionmaker() as db, db.begin():
        await db.execute(update(User).where(User.id == user.id).values(time_do_coracao=time_id))


@router.put(
    "/time-do-coracao",
    responses={status.HTTP_404_NOT_FOUND: {"description": "Time não encontrado"}},
)
async def set_favorite_team(
    request: Request, user: CurrentUser, escolha: EscolhaDoTime
) -> TimeResumo:
    """Escolhe o time do coração; só vale um time que a plataforma mostra."""
    detalhe = await request.app.state.futebol.atual().time(escolha.time_id)
    if detalhe is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "time não encontrado")
    await _gravar(request, user, detalhe.time.id)
    logger.info("time do coração escolhido", user_id=str(user.id))
    return resumo_do_time(detalhe.time)


@router.delete("/time-do-coracao", status_code=status.HTTP_204_NO_CONTENT)
async def clear_favorite_team(request: Request, user: CurrentUser) -> Response:
    await _gravar(request, user, None)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
