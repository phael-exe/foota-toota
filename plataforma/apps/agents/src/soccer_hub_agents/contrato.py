"""O que a API manda ao agente além da conversa, e a forma do executor de um run."""

from collections.abc import AsyncGenerator, Awaitable, Callable
from datetime import datetime

from ag_ui.core import BaseEvent, RunAgentInput
from pydantic import BaseModel


class TimeDoUsuario(BaseModel):
    nome_curto: str


class Usuario(BaseModel):
    nome: str | None = None
    time_do_coracao: TimeDoUsuario | None = None


class Contexto(BaseModel):
    """O `forwardedProps` do run: quem pergunta e o "agora" da plataforma (a API decide os dois)."""

    usuario: Usuario = Usuario()
    agora: datetime | None = None


# O `message` do RUN_ERROR é o que a tela mostra; o `code` fica estável para o log e os testes.
FALHA = "Não consegui responder agora. Tente de novo em instantes."
MENSAGENS_DE_ERRO = {
    "llm_timeout": "O assistente demorou demais para responder. Tente de novo.",
    "llm_ocupado": "O assistente está ocupado agora. Tente de novo em instantes.",
    "tempo_esgotado": "A resposta passou do tempo. Tente uma pergunta mais direta.",
}


def mensagem_de_erro(codigo: str) -> str:
    return MENSAGENS_DE_ERRO.get(codigo, FALHA)


class EntradaInvalida(ValueError):
    """A conversa não termina numa pergunta: não há o que responder."""


Executor = Callable[[RunAgentInput, Contexto], AsyncGenerator[BaseEvent]]
# Monta o executor de um run: lista as ferramentas do MCP a cada vez.
FabricaDeExecutor = Callable[[], Awaitable[Executor]]
