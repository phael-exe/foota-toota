"""Os modelos do agente, montados só com a configuração: o Claude e a OpenAI de reserva (ADR 0012).

O Claude é o principal. A OpenAI atende o run quando ele falha e, sem chave da Anthropic, atende
sozinha.
"""

from typing import Any, NamedTuple

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from soccer_hub_agents.settings import Settings

# Por chamada ao modelo; o run inteiro tem o teto dele (rotas.py).
TEMPO_LIMITE_SEGUNDOS = 30.0
# Uma tentativa a mais em erro de rede ou 5xx; mais que isso estoura o teto do run. Com uma reserva
# a postos, o principal não repete: a OpenAI é a segunda tentativa, e o tempo do run é curto.
TENTATIVAS = 1
# Só o LLM falso não pede chave; o SDK pegaria a de quem roda (ANTHROPIC_API_KEY) se ela faltasse.
SEM_CHAVE = SecretStr("llm-falso")
# Os modelos de raciocínio da OpenAI. Os `gpt-5*` aceitam o `AGENTS_EFFORT`; os `gpt-6*` recusam
# ferramentas com raciocínio na Chat Completions, e o agente vive de ferramentas: vão com "none".
PREFIXO_GPT5 = "gpt-5"
PREFIXO_GPT6 = "gpt-6"


class Modelos(NamedTuple):
    principal: BaseChatModel
    reservas: list[BaseChatModel]


def _url(valor: object) -> str | None:
    return str(valor).rstrip("/") if valor else None


def criar_claude(
    settings: Settings,
    *,
    tentativas: int = TENTATIVAS,
    modelo: str | None = None,
    max_tokens: int | None = None,
    tempo_limite: float = TEMPO_LIMITE_SEGUNDOS,
) -> ChatAnthropic:
    """`modelo`, `max_tokens` e `tempo_limite` são para o classificador do filtro (`filtro.py`)."""
    modelo = modelo or settings.AGENTS_MODEL
    extra: dict[str, Any] = {}
    if modelo == "claude-sonnet-5-5":
        # Uma recusa do classificador de segurança é refeita num modelo de fallback, do lado da API,
        # em vez de virar erro na tela. O Haiku 5.5 não tem fallback do lado do servidor.
        extra = {
            "betas": ["server-side-fallback-2026-07-01"],
            "model_kwargs": {"fallbacks": "default"},
        }
    url = _url(settings.AGENTS_LLM_URL)
    parametros: dict[str, Any] = {
        "model": modelo,
        "max_tokens": max_tokens or settings.AGENTS_MAX_TOKENS,
        "effort": settings.AGENTS_EFFORT,
        "timeout": tempo_limite,
        "max_retries": tentativas,
        "api_key": settings.ANTHROPIC_API_KEY or SEM_CHAVE,
        **({"anthropic_api_url": url} if url else {}),
        **extra,
    }
    return ChatAnthropic(**parametros)


def criar_openai(
    settings: Settings,
    *,
    tentativas: int = TENTATIVAS,
    max_tokens: int | None = None,
    tempo_limite: float = TEMPO_LIMITE_SEGUNDOS,
) -> ChatOpenAI:
    url = _url(settings.AGENTS_FALLBACK_LLM_URL)
    modelo = settings.AGENTS_FALLBACK_MODEL
    parametros: dict[str, Any] = {
        "model": modelo,
        # O ChatOpenAI manda como `max_completion_tokens`, o nome que os modelos novos pedem.
        "max_tokens": max_tokens or settings.AGENTS_MAX_TOKENS,
        "timeout": tempo_limite,
        "max_retries": tentativas,
        "api_key": settings.OPENAI_API_KEY or SEM_CHAVE,
        # A Chat Completions: o mesmo formato que a OpenAI falsa serve, sem estado no servidor.
        "use_responses_api": False,
        **({"base_url": url} if url else {}),
    }
    # Nunca `temperature`: os modelos de raciocínio só aceitam o padrão.
    if modelo.startswith(PREFIXO_GPT5):
        parametros["reasoning_effort"] = settings.AGENTS_EFFORT
    elif modelo.startswith(PREFIXO_GPT6):
        parametros["reasoning_effort"] = "none"
    return ChatOpenAI(**parametros)


def criar_modelos(settings: Settings) -> Modelos:
    """O Claude na frente e a OpenAI de reserva; só a que tiver chave (ou o LLM falso) entra.

    Sem a chave da Anthropic, a OpenAI vira a principal e não há reserva.
    """
    tem_claude = bool(settings.ANTHROPIC_API_KEY or settings.AGENTS_LLM_URL)
    tem_openai = bool(settings.OPENAI_API_KEY or settings.AGENTS_FALLBACK_LLM_URL)
    if tem_claude and tem_openai:
        # Nenhum dos dois repete: cada nova tentativa custaria 30 s de um run que tem teto de 75 s.
        return Modelos(criar_claude(settings, tentativas=0), [criar_openai(settings, tentativas=0)])
    if tem_claude:
        return Modelos(criar_claude(settings), [])
    return Modelos(criar_openai(settings), [])
