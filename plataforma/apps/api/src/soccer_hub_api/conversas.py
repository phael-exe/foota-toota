"""As conversas do chat, guardadas por pessoa (ADR 0015).

Quem grava é o `chat.py`, ao fim de cada resposta que termina bem: ele já lê todos os eventos do
stream e monta a troca (a pergunta, a resposta e o vídeo, se houver). Aqui ficam o que se guarda, os
limites e as rotas para listar, abrir e apagar. Só texto e o vídeo da resposta: nunca o
resultado das ferramentas. Nada daqui vai para o log além do `user_id` e de contagens.
"""

import re
import uuid
from datetime import timedelta
from typing import Annotated, Any, Literal

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import ColumnElement, delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from soccer_hub_api.auth import CurrentUser, exigir_a_mesma_origem
from soccer_hub_api.models import Conversa
from soccer_hub_api.paths import API_PREFIX

logger = structlog.get_logger("soccer_hub_api.conversas")

# Os limites por pessoa: o que passa deles sai, as mais antigas primeiro.
LIMITE_DE_CONVERSAS = 50
MAX_DE_MENSAGENS = 100
VALIDADE = timedelta(days=90)
TAMANHO_DO_TITULO = 60
TAMANHO_MAXIMO_DO_TEXTO = 20_000
# O padrão dos ids do YouTube: o mesmo que os agentes e o site conferem (ADR 0014).
ID_DO_VIDEO = re.compile(r"[A-Za-z0-9_-]{11}")


class VideoGuardado(BaseModel):
    video_id: Annotated[str, Field(pattern=ID_DO_VIDEO.pattern)]
    titulo: Annotated[str, Field(min_length=1, max_length=200)]
    canal: Annotated[str, Field(min_length=1, max_length=100)]


class MensagemGuardada(BaseModel):
    """Uma mensagem como o site a mostra: o texto e, na resposta, o vídeo."""

    id: Annotated[str, Field(min_length=1, max_length=100)]
    role: Literal["user", "assistant"]
    texto: Annotated[str, Field(max_length=TAMANHO_MAXIMO_DO_TEXTO)]
    video: VideoGuardado | None = None


class ResumoDaConversa(BaseModel):
    thread_id: uuid.UUID
    titulo: str
    atualizada_em: AwareDatetime
    mensagens: int


class DetalheDaConversa(BaseModel):
    model_config = ConfigDict(extra="forbid")

    thread_id: uuid.UUID
    titulo: str
    atualizada_em: AwareDatetime
    mensagens: list[MensagemGuardada]


def titulo_da(pergunta: str) -> str:
    """A primeira pergunta, com os espaços colapsados e cortada no limite."""
    limpo = " ".join(pergunta.split())
    if len(limpo) <= TAMANHO_DO_TITULO:
        return limpo or "Conversa"
    return limpo[: TAMANHO_DO_TITULO - 1].rstrip() + "…"


async def registrar_troca(
    sessionmaker: async_sessionmaker[AsyncSession],
    user_id: uuid.UUID,
    thread_id: uuid.UUID,
    pergunta: MensagemGuardada,
    resposta: MensagemGuardada,
) -> None:
    """Acrescenta a pergunta e a resposta à conversa (criando-a na primeira troca).

    Tudo numa transação: a linha é travada para duas abas na mesma conversa não perderem
    mensagem; o que já está lá (pelo id) não duplica; sobram as últimas `MAX_DE_MENSAGENS`; e a
    limpeza (as conversas com mais de 90 dias e as que passam de 50) acontece aqui, na escrita: o
    Cloud Run não tem relógio entre as requisições.
    """
    novas = [m.model_dump(mode="json", exclude_none=True) for m in (pergunta, resposta)]
    async with sessionmaker() as db, db.begin():
        # Uma gravação por pessoa de cada vez: a limpeza das que passam de 50 vê a conversa que a
        # outra aba acabou de gravar, em vez de apagá-la (ou de as duas se travarem).
        await db.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(str(user_id), 0))))
        await db.execute(
            pg_insert(Conversa)
            .values(
                user_id=user_id,
                thread_id=thread_id,
                titulo=titulo_da(pergunta.texto),
                mensagens=[],
            )
            .on_conflict_do_nothing(index_elements=["user_id", "thread_id"])
        )
        linha = (
            await db.execute(
                select(Conversa)
                .where(Conversa.user_id == user_id, Conversa.thread_id == thread_id)
                .with_for_update()
            )
        ).scalar_one()
        existentes: list[dict[str, Any]] = linha.mensagens
        ids = {m["id"] for m in existentes}
        linha.mensagens = [*existentes, *(m for m in novas if m["id"] not in ids)][
            -MAX_DE_MENSAGENS:
        ]
        # O gatilho põe o `updated_at` de agora na linha; a limpeza vem depois, com ela já salva.
        await db.flush()
        await db.execute(
            delete(Conversa).where(
                Conversa.user_id == user_id, Conversa.updated_at < func.now() - VALIDADE
            )
        )
        excedentes = (
            select(Conversa.id)
            .where(Conversa.user_id == user_id)
            .order_by(Conversa.updated_at.desc())
            .offset(LIMITE_DE_CONVERSAS)
        )
        await db.execute(delete(Conversa).where(Conversa.id.in_(excedentes)))
    logger.info("conversa gravada", user_id=str(user_id), mensagens=len(linha.mensagens))


def _dentro_da_validade() -> ColumnElement[bool]:
    # A limpeza só roda ao gravar: quem não volta a conversar ainda tem as vencidas no banco, e a
    # política promete que elas somem em 90 dias.
    return Conversa.updated_at >= func.now() - VALIDADE


router = APIRouter(
    prefix=f"{API_PREFIX}/conversas",
    tags=["conversas"],
    dependencies=[Depends(exigir_a_mesma_origem)],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "Não autenticado"},
        status.HTTP_403_FORBIDDEN: {"description": "Origem não permitida"},
    },
)

NAO_ENCONTRADA: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "Conversa não encontrada"}
}


@router.get("")
async def list_conversations(request: Request, user: CurrentUser) -> list[ResumoDaConversa]:
    """As conversas da pessoa, da mais recente à mais antiga."""
    async with request.app.state.sessionmaker() as db:
        linhas = await db.execute(
            select(
                Conversa.thread_id,
                Conversa.titulo,
                Conversa.updated_at,
                func.jsonb_array_length(Conversa.mensagens),
            )
            .where(Conversa.user_id == user.id, _dentro_da_validade())
            .order_by(Conversa.updated_at.desc())
            .limit(LIMITE_DE_CONVERSAS)
        )
        return [
            ResumoDaConversa(thread_id=t, titulo=titulo, atualizada_em=quando, mensagens=n)
            for t, titulo, quando, n in linhas.all()
        ]


@router.get("/{thread_id}", responses=NAO_ENCONTRADA)
async def get_conversation(
    request: Request, user: CurrentUser, thread_id: uuid.UUID
) -> DetalheDaConversa:
    """A conversa com as mensagens. A de outra pessoa é 404, como se não existisse."""
    async with request.app.state.sessionmaker() as db:
        linha = (
            await db.execute(
                select(Conversa).where(
                    Conversa.user_id == user.id,
                    Conversa.thread_id == thread_id,
                    _dentro_da_validade(),
                )
            )
        ).scalar_one_or_none()
    if linha is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "conversa não encontrada")
    return DetalheDaConversa(
        thread_id=linha.thread_id,
        titulo=linha.titulo,
        atualizada_em=linha.updated_at,
        mensagens=[MensagemGuardada.model_validate(m) for m in linha.mensagens],
    )


@router.delete("/{thread_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NAO_ENCONTRADA)
async def delete_conversation(
    request: Request, user: CurrentUser, thread_id: uuid.UUID
) -> Response:
    async with request.app.state.sessionmaker() as db, db.begin():
        apagadas = await db.execute(
            delete(Conversa)
            .where(Conversa.user_id == user.id, Conversa.thread_id == thread_id)
            .returning(Conversa.id)
        )
        if apagadas.first() is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "conversa não encontrada")
    logger.info("conversa apagada", user_id=str(user.id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_all_conversations(request: Request, user: CurrentUser) -> Response:
    """Apaga todas as conversas da pessoa."""
    async with request.app.state.sessionmaker() as db, db.begin():
        await db.execute(delete(Conversa).where(Conversa.user_id == user.id))
    logger.info("conversas apagadas", user_id=str(user.id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
