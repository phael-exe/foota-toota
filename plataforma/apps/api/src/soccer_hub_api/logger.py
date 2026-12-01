"""Logs da API: a configuração comum dos serviços (`soccer_hub_logs`), com as settings da API.

Nunca registre conteúdo de usuário (mensagens do chat, dados de perfil). Registre ids, tamanhos e
durações.
"""

from soccer_hub_api.settings import Settings
from soccer_hub_logs import REDACTED, SENSITIVE_SEGMENTS, redact_sensitive
from soccer_hub_logs import configure_logging as _configure

__all__ = ["REDACTED", "SENSITIVE_SEGMENTS", "configure_logging", "redact_sensitive"]


def configure_logging(settings: Settings) -> None:
    _configure(settings.APP_ENV, settings.LOG_LEVEL)
