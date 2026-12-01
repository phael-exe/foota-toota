"""Logs dos serviços da plataforma: JSON no stdout (QA e prod) e legível em local.

Nunca registre conteúdo de usuário (mensagens do chat, dados de perfil). Registre ids, tamanhos e
durações. Exceção também não carrega conteúdo: a mensagem dela vai para o log.
"""

import logging
import re
import sys
from collections.abc import Mapping, MutableMapping
from typing import Any, Literal

import structlog

LogLevel = Literal["critical", "error", "warning", "info", "debug"]

_LEVELS: dict[LogLevel, int] = {
    "critical": logging.CRITICAL,
    "error": logging.ERROR,
    "warning": logging.WARNING,
    "info": logging.INFO,
    "debug": logging.DEBUG,
}

# Uma chave é sensível se algum segmento do nome (separado por _, - ou camelCase) estiver aqui.
# "tokens", no plural, fica de fora: input_tokens e output_tokens são métricas de uso.
# "session" também fica de fora: session_id correlaciona o log sem ser credencial.
SENSITIVE_SEGMENTS = frozenset(
    {
        "apikey",
        "auth",
        "authorization",
        "bearer",
        "cookie",
        "cookies",
        "credential",
        "credentials",
        "jwt",
        "key",
        "password",
        "passwords",
        "secret",
        "secrets",
        "token",
    }
)
REDACTED = "[removido]"

# Separa em _, - e espaço, e no camelCase, inclusive depois de sigla (OpenAIKey: Open, AI, Key).
_SEGMENT_SEPARATOR = re.compile(
    r"[_\-\s]+"  # separadores
    r"|(?<=[a-z0-9])(?=[A-Z])"  # accessToken
    r"|(?<=[A-Z])(?=[A-Z][a-z])"  # OpenAIKey
)

# Header como par (nome, valor), no formato do ASGI e do httpx.
_HEADER_PAIR = 2

# Loggers do uvicorn: passam pelo mesmo formatador, em vez do formato próprio dele.
_UVICORN_LOGGERS = ("uvicorn", "uvicorn.error")
# O de acesso do uvicorn grava a URL com a query string e o IP: fica mudo, e quem registra o
# acesso é o AccessLogMiddleware.
_UVICORN_ACCESS_LOGGER = "uvicorn.access"
# Registram a URL inteira (com a query) em INFO; o authlib, em DEBUG, até o code_verifier do login.
_URL_LOGGERS = ("httpx", "httpx2", "httpcore", "authlib")


def _as_text(key: Any) -> Any:
    # Chave em bytes (headers do ASGI) vira texto: o JSON não aceita bytes como chave.
    return key.decode(errors="replace") if isinstance(key, bytes) else key


def _is_sensitive(key: str | bytes) -> bool:
    return any(
        part.lower() in SENSITIVE_SEGMENTS for part in _SEGMENT_SEPARATOR.split(_as_text(key))
    )


def _redact(value: Any) -> Any:
    # Devolve cópias: alterar o dicionário de quem chamou (headers de uma requisição) o quebraria.
    if isinstance(value, Mapping):
        return {
            _as_text(key): REDACTED
            if isinstance(key, str | bytes) and _is_sensitive(key)
            else _redact(item)
            for key, item in value.items()
        }
    # Tupla continua tupla: o exc_info do logging padrão é uma, e o format_exc_info só a reconhece.
    if isinstance(value, tuple):
        # Par (nome, valor), como os headers do ASGI e do httpx: o nome decide.
        if (
            len(value) == _HEADER_PAIR
            and isinstance(value[0], str | bytes)
            and _is_sensitive(value[0])
        ):
            return (value[0], REDACTED)
        return tuple(_redact(item) for item in value)
    if isinstance(value, list):
        return [_redact(item) for item in value]
    return value


def redact_sensitive(
    _logger: Any, _method: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    for key in list(event_dict):
        event_dict[key] = REDACTED if _is_sensitive(key) else _redact(event_dict[key])
    return event_dict


def add_severity(
    _logger: Any, _method: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    # O Cloud Logging lê o nível do campo "severity"; sem ele, todo log chega sem severidade.
    event_dict["severity"] = str(event_dict.get("level", "info")).upper()
    return event_dict


def configure_logging(app_env: str, log_level: LogLevel) -> None:
    """Configura o structlog e o logging padrão. Pode ser chamada de novo (testes, reload)."""
    level = _LEVELS[log_level]
    shared: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        redact_sensitive,
    ]
    # A pilha da exceção sai como texto, sem as variáveis locais (que podem ter dado de usuário).
    renderers: list[Any] = (
        [
            structlog.dev.ConsoleRenderer(
                colors=False, exception_formatter=structlog.dev.plain_traceback
            )
        ]
        if app_env == "local"
        else [
            structlog.processors.format_exc_info,
            add_severity,
            structlog.processors.JSONRenderer(),
        ]
    )

    structlog.configure(
        processors=[*shared, structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.make_filtering_bound_logger(level),
        # Sem cache: permite reconfigurar nos testes e no reload.
        cache_logger_on_first_use=False,
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        structlog.stdlib.ProcessorFormatter(
            foreign_pre_chain=shared,
            processors=[structlog.stdlib.ProcessorFormatter.remove_processors_meta, *renderers],
        )
    )
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)

    for name in _UVICORN_LOGGERS:
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers = []
        uvicorn_logger.propagate = True

    access = logging.getLogger(_UVICORN_ACCESS_LOGGER)
    access.handlers = []
    access.propagate = False

    for name in _URL_LOGGERS:
        logging.getLogger(name).setLevel(max(level, logging.WARNING))
