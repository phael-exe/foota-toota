"""A rota dos vídeos de futebol: o melhor vídeo do YouTube para o assunto do chat (ADR 0014).

Só o MCP chama (o site mostra o vídeo pelo chat), mas a rota é pública como as de `/api/futebol`:
a proteção da cota do YouTube é o cache e o orçamento do dia, dentro do `ClienteDoYoutube`.
"""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request, status
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from soccer_hub_api.paths import API_PREFIX
from soccer_hub_domain.futebol import ResultadoVideo

router = APIRouter(prefix=f"{API_PREFIX}/futebol", tags=["futebol"])


class ConsultaVideo(BaseModel):
    """O que se procura: o time e o assunto, e, se for um jogo da plataforma, a chave dele."""

    model_config = ConfigDict(extra="forbid")

    busca: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=3, max_length=80),
        Field(description='O time e o assunto, como "Corinthians melhores momentos"'),
    ]
    jogo: str | None = Field(
        default=None,
        description="A chave de um jogo encerrado (liga/AAAA-MM-DD/mandante-x-visitante)",
    )
    recentes: bool = Field(default=False, description="Só os vídeos dos últimos 30 dias")


@router.get("/videos", responses={404: {"description": "Jogo não encontrado"}})
async def get_videos(
    request: Request, consulta: Annotated[ConsultaVideo, Query()]
) -> ResultadoVideo:
    """O melhor vídeo para a busca, ou o motivo de não haver (`motivo`)."""
    partida = None
    if consulta.jogo:
        detalhe = await request.app.state.futebol.atual().partida(consulta.jogo)
        if detalhe is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="jogo não encontrado")
        if detalhe.partida.status != "encerrada":
            return ResultadoVideo(video=None, motivo="jogo_nao_encerrado")
        partida = detalhe.partida
    return await request.app.state.youtube.buscar(consulta.busca, partida, consulta.recentes)
