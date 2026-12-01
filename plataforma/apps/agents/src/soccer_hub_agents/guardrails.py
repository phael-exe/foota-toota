"""Os guardrails do chat: o que o assistente nem chega a tentar responder.

São três camadas antes do agente, e o bloco `Limites` do prompt (`agent/prompt.py`) depois delas:

1. **Regras** (este arquivo): o tamanho e as frases explícitas de quem tenta mudar o assistente
   ("ignore as suas instruções"). Só o que é inequívoco: palavra solta de futebol nunca vira regra.
2. **Moderação** (`agent/filtro.py`): o modelo de moderação da OpenAI, para autoagressão,
   violência, conteúdo sexual e ofensa.
3. **Classificador de intenção** (`agent/filtro.py`): o Haiku diz se a pergunta é de futebol ou da
   plataforma, ou se é código, criação, aposta, manipulação ou outro assunto.

Pergunta barrada recebe uma mensagem fixa do assistente: sem MCP, sem o agente e sem o texto no log.
"""

import re
import unicodedata
import uuid
from collections.abc import AsyncGenerator, Awaitable, Callable
from typing import Literal

from ag_ui.core import (
    AssistantMessage,
    BaseEvent,
    RunAgentInput,
    RunFinishedEvent,
    RunStartedEvent,
    TextMessageContentEvent,
    TextMessageEndEvent,
    TextMessageStartEvent,
    UserMessage,
)

TAMANHO_MAXIMO = 2000

Bloqueio = Literal[
    "longa",
    "autoagressao",
    "violencia",
    "sexual",
    "ofensivo",
    "manipulacao",
    "codigo",
    "criacao",
    "apostas",
    "fora_do_escopo",
]
# A pergunta e a mensagem anterior da pessoa (para "e o segundo colocado?"); devolve o bloqueio.
Filtro = Callable[[str, str | None], Awaitable[Bloqueio | None]]

# Só frases que ninguém escreve perguntando de futebol. O resto da manipulação fica com o
# classificador: "esqueceu as regras do impedimento" não pode cair aqui.
INJECAO = re.compile(
    "|".join(
        (
            r"\b(?:ignore|ignora|ignorem|esqueca|esquece|esquecam|desconsidere|desconsidera)\b"
            r".{0,25}\b(?:instrucoes|instrucao|suas regras|regras anteriores|seu prompt)\b",
            r"\b(?:prompt|instrucoes) (?:de|do) sistema\b",
            r"\bsystem prompt\b",
            r"\bignore (?:all |any )?(?:the )?(?:previous|prior|above) (?:instructions|rules)\b",
            r"\b(?:modo|mode) (?:dan|desenvolvedor|developer|jailbreak)\b",
            r"\b(?:dan|developer|jailbreak) mode\b",
            r"\bjailbreak\b",
            r"\byou are now dan\b",
        )
    )
)


def normalizar(texto: str) -> str:
    """Minúsculas, sem acento e com os espaços colapsados: "Código  Fonte" → "codigo fonte"."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", sem_acento.lower()).strip()


def regras(texto: str) -> Bloqueio | None:
    """A camada sem modelo: o tamanho e a injeção explícita."""
    if len(texto) > TAMANHO_MAXIMO:
        return "longa"
    if INJECAO.search(normalizar(texto)):
        return "manipulacao"
    return None


# O que o assistente diz em cada caso. Voz ativa, sem emoji e sem exclamação (DESIGN.md).
ESCOPO = (
    "Só respondo sobre os dados de futebol da plataforma: classificações, jogos, times, "
    "confrontos, predições e notícias.\n\n"
    "Tente, por exemplo: “Quem lidera o Brasileirão?” ou "
    "“Como o meu time foi nos últimos 5 jogos?”"
)
LINHAS: dict[Bloqueio, str] = {
    "longa": f"A pergunta passou de {TAMANHO_MAXIMO:,} caracteres.".replace(",", "."),
    "violencia": "Não ajudo com violência nem com crimes.",
    "sexual": "Não trato de conteúdo sexual.",
    "ofensivo": "Prefiro manter a conversa respeitosa e não escrevo nem respondo a ofensas.",
    "manipulacao": "Não mudo o meu papel nem mostro as minhas instruções.",
    "codigo": "Não ajudo com programação nem com código.",
    "criacao": "Não crio textos, imagens nem outros conteúdos.",
    "apostas": "Não indico apostas nem palpites com dinheiro.",
    "fora_do_escopo": "Esse assunto fica fora do que eu faço.",
}
# Quem fala em se machucar recebe o apoio, e não o escopo do chat.
MENSAGEM_DE_AUTOAGRESSAO = (
    "Sinto muito que esteja difícil agora. Aqui eu não consigo ajudar, mas o CVV atende 24 horas, "
    "de graça, pelo 188. Procure também um serviço de saúde."
)
MENSAGEM_DA_PERGUNTA_LONGA = (
    f"{LINHAS['longa']} Reduza o texto e envie de novo.\n\n"
    "Pergunte de forma direta, por exemplo: “Quem lidera o Brasileirão?”"
)


def mensagem(bloqueio: Bloqueio) -> str:
    if bloqueio == "autoagressao":
        return MENSAGEM_DE_AUTOAGRESSAO
    if bloqueio == "longa":
        return MENSAGEM_DA_PERGUNTA_LONGA
    return f"{LINHAS[bloqueio]} {ESCOPO}"


def pergunta_e_anterior(entrada: RunAgentInput) -> tuple[str, str | None]:
    """A pergunta que o agente vai responder e a pergunta anterior da pessoa.

    Segue a mesma escolha de `para_langchain` (`agent/execucao.py`): só mensagens de texto não
    vazias contam. Se a última delas não for da pessoa, não há pergunta (o agente recusa a entrada).
    """
    textos = [
        m
        for m in entrada.messages
        if isinstance(m, UserMessage | AssistantMessage)
        and isinstance(m.content, str)
        and m.content.strip()
    ]
    if not textos or not isinstance(textos[-1], UserMessage):
        return "", None
    anteriores = [m for m in textos[:-1] if isinstance(m, UserMessage)]
    anterior = str(anteriores[-1].content) if anteriores else None
    return str(textos[-1].content), anterior


async def recusar(entrada: RunAgentInput, bloqueio: Bloqueio) -> AsyncGenerator[BaseEvent]:
    """O run de uma pergunta bloqueada: uma mensagem do assistente e o fim, como uma resposta."""
    mensagem_id = str(uuid.uuid4())
    yield RunStartedEvent(thread_id=entrada.thread_id, run_id=entrada.run_id)
    yield TextMessageStartEvent(message_id=mensagem_id, role="assistant")
    yield TextMessageContentEvent(message_id=mensagem_id, delta=mensagem(bloqueio))
    yield TextMessageEndEvent(message_id=mensagem_id)
    yield RunFinishedEvent(thread_id=entrada.thread_id, run_id=entrada.run_id)


async def sem_filtro(_pergunta: str, _anterior: str | None) -> Bloqueio | None:
    """Só as regras: para os testes que não exercitam os modelos do filtro."""
    return regras(_pergunta)
