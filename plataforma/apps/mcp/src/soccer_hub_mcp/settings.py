"""Configuração do MCP, validada na subida, como a da API (os mesmos `env/*.env`)."""

from collections.abc import Mapping
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, ValidationError, field_validator

from soccer_hub_logs import LogLevel


class Settings(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    APP_ENV: Literal["local", "qa", "prod"] = "local"
    LOG_LEVEL: LogLevel = "info"
    MCP_HOST: str = "127.0.0.1"
    # Nome próprio, e não o PORT: os env/*.env são os mesmos da API, que usa o PORT.
    MCP_PORT: int = Field(default=8002, ge=1, le=65535)
    # A API, de onde vêm os dados: o MCP só lê as rotas públicas /api/futebol/*.
    MCP_API_URL: HttpUrl

    @field_validator("MCP_API_URL")
    @classmethod
    def _so_a_origem(cls, url: HttpUrl) -> HttpUrl:
        if url.path not in (None, "", "/") or url.query or url.username:
            raise ValueError("só a origem da API (https://host[:porta]), sem caminho nem usuário")
        return url


class InvalidSettingsError(Exception):
    def __init__(self, issues: list[str]) -> None:
        self.issues = issues
        lines = "\n".join(f"  - {issue}" for issue in issues)
        super().__init__(f"Variáveis de ambiente inválidas:\n{lines}")


def parse_settings(environ: Mapping[str, str]) -> Settings:
    """Valor vazio vale como ausente, como na API: `MCP_API_URL=` num env versionado é "falta"."""
    present = {key: value for key, value in environ.items() if value.strip()}
    try:
        return Settings.model_validate(present)
    except ValidationError as error:
        issues = [
            f"{'.'.join(str(p) for p in e['loc'])}: "
            + ("obrigatória" if e["type"] == "missing" else e["msg"].removeprefix("Value error, "))
            for e in error.errors()
        ]
        raise InvalidSettingsError(issues) from None
