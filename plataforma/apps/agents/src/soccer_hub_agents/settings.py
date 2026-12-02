"""Configuração dos agentes, validada na subida, como a da API (os mesmos `env/*.env`)."""

from collections.abc import Mapping
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, SecretStr, ValidationError

from soccer_hub_logs import LogLevel

# Ligam o tracing do LangSmith ou mudam o formato das mensagens sozinhas, só por existirem: o chat
# sairia do processo sem ninguém decidir.
PREFIXOS_RECUSADOS = ("LANGSMITH_", "LANGCHAIN_")
NOMES_RECUSADOS = frozenset({"LC_OUTPUT_VERSION", "SSLKEYLOGFILE"})


class Settings(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    APP_ENV: Literal["local", "qa", "prod"] = "local"
    LOG_LEVEL: LogLevel = "info"
    AGENTS_HOST: str = "127.0.0.1"
    # Nome próprio, e não o PORT: os env/*.env são os mesmos da API, que usa o PORT.
    AGENTS_PORT: int = Field(default=8001, ge=1, le=65535)
    # O modelo do Claude (o principal): o Haiku 5.5 e o Sonnet 5.5 estão em teste (as perguntas de
    # referência decidem).
    AGENTS_MODEL: Literal["claude-haiku-5-5", "claude-sonnet-5-5"] = "claude-haiku-5-5"
    AGENTS_EFFORT: Literal["low", "medium", "high"] = "low"
    AGENTS_MAX_TOKENS: int = Field(default=4000, ge=256, le=32000)
    # O endpoint MCP das ferramentas de dados (apps/mcp).
    AGENTS_MCP_URL: HttpUrl
    # Vazio, o pedido vai à API da Anthropic; com valor, a um LLM falso no mesmo formato (os testes,
    # o E2E e o desenvolvimento sem gastar crédito). Recusado em prod.
    AGENTS_LLM_URL: HttpUrl | None = None
    ANTHROPIC_API_KEY: SecretStr | None = None
    # Por onde o Claude é chamado (ADR 0019): a API da Anthropic, com a chave, ou o Vertex AI do
    # projeto do GCP, com a conta de serviço de quem roda (sem chave, cobrado no GCP).
    AGENTS_LLM_PROVEDOR: Literal["anthropic", "vertex"] = "anthropic"
    # O projeto e a região do Vertex AI. "global" é o recomendado para o Claude; "us", "eu" ou uma
    # região (us-east5, europe-west1...) prendem o processamento nela.
    AGENTS_VERTEX_PROJETO: str | None = Field(
        default=None, pattern=r"^[a-z][a-z0-9-]{4,28}[a-z0-9]$"
    )
    AGENTS_VERTEX_REGIAO: str = Field(
        default="global", pattern=r"^(global|us|eu|[a-z]+-[a-z]+\d+)$"
    )
    # O fallback (ADR 0012): a OpenAI atende o run quando o Claude falha, ou sozinha quando não há
    # chave da Anthropic. O nome é livre porque os modelos da OpenAI mudam mais que os daqui.
    OPENAI_API_KEY: SecretStr | None = None
    AGENTS_FALLBACK_MODEL: str = Field(default="gpt-6-luna", min_length=1)
    # Vazio, o pedido vai à API da OpenAI; com valor, a uma OpenAI falsa (testes e E2E). Recusado em
    # prod.
    AGENTS_FALLBACK_LLM_URL: HttpUrl | None = None
    # Em local, quem chama a rota do agente manda este segredo. No Cloud Run, quem confere é o
    # próprio Cloud Run (o serviço é privado, e só a conta da API o invoca).
    AGENTS_TOKEN_INTERNO: SecretStr | None = None

    @property
    def com_claude(self) -> bool:
        """Se o Claude está disponível: com a chave, pelo Vertex AI ou com o LLM falso."""
        return bool(
            self.AGENTS_LLM_URL or self.ANTHROPIC_API_KEY or self.AGENTS_LLM_PROVEDOR == "vertex"
        )


class InvalidSettingsError(Exception):
    def __init__(self, issues: list[str]) -> None:
        self.issues = issues
        lines = "\n".join(f"  - {issue}" for issue in issues)
        super().__init__(f"Variáveis de ambiente inválidas:\n{lines}")


def parse_settings(environ: Mapping[str, str]) -> Settings:
    """Valor vazio vale como ausente, como na API. Junta todos os problemas numa mensagem só."""
    issues = [
        f"{nome}: recusada (liga telemetria ou muda o comportamento do LangChain)"
        for nome in environ
        if nome.startswith(PREFIXOS_RECUSADOS) or nome in NOMES_RECUSADOS
    ]
    present = {key: value for key, value in environ.items() if value.strip()}
    settings = None
    try:
        settings = Settings.model_validate(present)
    except ValidationError as error:
        issues += [
            f"{'.'.join(str(p) for p in e['loc'])}: "
            + ("obrigatória" if e["type"] == "missing" else e["msg"].removeprefix("Value error, "))
            for e in error.errors()
        ]
    if settings:
        if settings.APP_ENV == "prod" and settings.AGENTS_LLM_URL:
            issues.append("AGENTS_LLM_URL: o LLM falso não roda em prod")
        if settings.APP_ENV == "prod" and settings.AGENTS_FALLBACK_LLM_URL:
            issues.append("AGENTS_FALLBACK_LLM_URL: a OpenAI falsa não roda em prod")
        vertex = settings.AGENTS_LLM_PROVEDOR == "vertex"
        if vertex and not settings.AGENTS_VERTEX_PROJETO:
            issues.append("AGENTS_VERTEX_PROJETO: obrigatória com AGENTS_LLM_PROVEDOR=vertex")
        if vertex and settings.ANTHROPIC_API_KEY:
            # Ficaria sem uso, e quem lê o ambiente acharia que é ela que paga o Claude.
            issues.append("ANTHROPIC_API_KEY: sem uso com AGENTS_LLM_PROVEDOR=vertex")
        tem_openai = settings.AGENTS_FALLBACK_LLM_URL or settings.OPENAI_API_KEY
        if not settings.com_claude and not tem_openai:
            issues.append(
                "ANTHROPIC_API_KEY ou OPENAI_API_KEY: ao menos uma é obrigatória "
                "(sem o AGENTS_LLM_URL e sem AGENTS_LLM_PROVEDOR=vertex)"
            )
    if issues or settings is None:
        raise InvalidSettingsError(issues)
    return settings
