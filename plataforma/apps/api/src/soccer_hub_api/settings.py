"""Configuração da API, validada na subida.

Os arquivos `env/*.env` e o `.env` pessoal são carregados pelo `dotenv-cli` nos scripts do
`package.json`; no container, as variáveis vêm do ambiente. Aqui só se valida o que o processo
recebeu.
"""

from collections.abc import Mapping
from typing import Literal
from urllib.parse import urlsplit

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    SecretStr,
    ValidationError,
    field_validator,
)
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

LogLevel = Literal["critical", "error", "warning", "info", "debug"]

# O driver assíncrono que o engine usa; outra URL falharia só na primeira consulta.
DATABASE_DRIVER = "postgresql+psycopg"

GOOGLE_DISCOVERY_URL = "https://accounts.google.com/.well-known/openid-configuration"
YOUTUBE_API_URL = "https://www.googleapis.com/youtube/v3"
# O AUTH_SECRET versionado no env/local.env: só serve para desenvolvimento.
DEV_AUTH_SECRET = "dev-only-auth-secret-0123456789abcdef"  # noqa: S105 (é o valor recusado)


def _check_database_url(url: str) -> str:
    try:
        driver = make_url(url).drivername
    except ArgumentError as error:
        raise ValueError("não é uma URL de banco válida") from error
    if driver != DATABASE_DRIVER:
        raise ValueError(f"precisa começar com {DATABASE_DRIVER}:// (veio {driver}://)")
    return url


class Settings(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    APP_ENV: Literal["local", "qa", "prod"] = "local"
    LOG_LEVEL: LogLevel = "info"
    API_HOST: str = "127.0.0.1"
    # O Cloud Run injeta PORT; o nome segue o dele para não precisar de tradução no deploy.
    PORT: int = Field(default=8000, ge=1, le=65535)
    # Fora do repr: a URL leva a senha do banco, e um repr acidental num log a vazaria.
    DATABASE_URL: str = Field(repr=False)

    # A origem pública do site (o web): monta o endereço de retorno do login e decide o cookie
    # Secure. O navegador só fala com ela; a API fica atrás do rewrite do web.
    APP_URL: str
    # Assina o cookie temporário do login (state, nonce e PKCE).
    AUTH_SECRET: SecretStr = Field(min_length=32)
    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: SecretStr
    # Só os testes trocam o provedor (por um falso, local); fora de local é sempre o Google.
    GOOGLE_DISCOVERY_URL: str = GOOGLE_DISCOVERY_URL
    SESSION_TTL_HOURS: int = Field(default=168, ge=1, le=2160)

    # Os dados de futebol, no formato do bucket do time de dados: uma pasta (a amostra congelada;
    # sem manifesto na raiz, vale a versão mais recente dentro dela) ou a URL do bucket.
    FUTEBOL_FONTE: str = "amostra"
    # O "agora" da plataforma. Vazio: com a amostra, a hora da exportação; com o bucket, o relógio.
    FUTEBOL_AGORA: AwareDatetime | None = None
    # Se a FUTEBOL_FONTE falhar na subida, a API sobe com esta (a amostra da imagem) e avisa.
    FUTEBOL_RESERVA: str = "amostra"
    # O recorte do que a plataforma mostra: todas as ligas do bucket, menos as ocultas (ids
    # separados por vírgula), para tirar uma liga do ar sem mudar código.
    FUTEBOL_LIGAS_OCULTAS: str = ""
    FUTEBOL_TEMPORADA_MINIMA: int = Field(default=2024, ge=2000, le=2100)
    FUTEBOL_NOTICIAS_POR_IDIOMA: int = Field(default=150, ge=1, le=2000)
    # De quanto em quanto tempo a API confere se o bucket tem exportação nova (0 desliga).
    FUTEBOL_RECARGA_MINUTOS: int = Field(default=30, ge=0, le=1440)
    # De quanto em quanto tempo a API confere o placar ao vivo do bucket (0 desliga; ADR 0020).
    FUTEBOL_AO_VIVO_SEGUNDOS: int = Field(default=60, ge=0, le=3600)

    # O chat (ADR 0011). A origem do serviço de agentes; vazia, o chat responde indisponível.
    CHAT_AGENTES_URL: HttpUrl | None = None
    # Quem pode usar o chat: e-mails separados por vírgula. Vazia, ninguém (o login segue aberto a
    # todos). É dado pessoal: fica no .env pessoal ou num segredo, nunca nos env/*.env.
    CHAT_EMAILS_PERMITIDOS: str = Field(default="", repr=False)
    # Perguntas por pessoa por dia, contadas na memória de cada instância; 0 é sem limite.
    CHAT_PERGUNTAS_POR_DIA: int = Field(default=0, ge=0, le=10000)
    # Em local, o segredo que os agentes conferem (o mesmo dos agentes, nos mesmos env/*.env).
    AGENTS_TOKEN_INTERNO: SecretStr | None = None

    # Os vídeos do chat (ADR 0014). Sem a chave, a busca responde "indisponível" e o chat avisa.
    YOUTUBE_API_KEY: SecretStr | None = Field(default=None, repr=False)
    # Buscas ao YouTube por dia, na memória de cada instância: cada uma gasta ~101 das 10.000
    # unidades grátis da cota, e a API roda em até 2 instâncias (49 × 2 × 101 < 10.000). 0 desliga.
    YOUTUBE_BUSCAS_POR_DIA: int = Field(default=45, ge=0, le=49)
    # Só os testes trocam o YouTube (por um falso, local); fora de local é sempre o do Google.
    YOUTUBE_API_URL: str = YOUTUBE_API_URL

    @property
    def ligas_ocultas(self) -> frozenset[str]:
        return frozenset(i.strip() for i in self.FUTEBOL_LIGAS_OCULTAS.split(",") if i.strip())

    @property
    def emails_do_chat(self) -> frozenset[str]:
        return frozenset(
            e.strip().lower() for e in self.CHAT_EMAILS_PERMITIDOS.split(",") if e.strip()
        )

    @field_validator("DATABASE_URL")
    @classmethod
    def _postgres_with_psycopg(cls, url: str) -> str:
        return _check_database_url(url)

    @field_validator("APP_URL")
    @classmethod
    def _origin_only(cls, url: str) -> str:
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.netloc:
            raise ValueError("precisa ser uma origem http(s), como http://localhost:3000")
        if parts.path not in ("", "/") or parts.query or parts.fragment:
            raise ValueError("só a origem, sem caminho (ex.: https://soccerhub.app)")
        # Na forma que o navegador manda no header Origin: host minúsculo e sem a porta padrão.
        netloc = parts.netloc.lower()
        default_port = {"http": ":80", "https": ":443"}[parts.scheme]
        return f"{parts.scheme}://{netloc.removesuffix(default_port)}"


class InvalidSettingsError(Exception):
    def __init__(self, issues: list[str]) -> None:
        self.issues = issues
        lines = "\n".join(f"  - {issue}" for issue in issues)
        super().__init__(f"Variáveis de ambiente inválidas:\n{lines}")


def _describe(error: dict) -> str:
    field = ".".join(str(part) for part in error["loc"])
    if error["type"] == "missing":
        return f"{field}: obrigatória"
    return f"{field}: {error['msg'].removeprefix('Value error, ')}"


def _raw_issues(present: Mapping[str, str]) -> list[str]:
    """Regras que cruzam variáveis; rodam mesmo quando o modelo falha, e a lista sai inteira."""
    if present.get("APP_ENV", "local") == "local":
        return []
    issues = []
    if present.get("GOOGLE_DISCOVERY_URL", GOOGLE_DISCOVERY_URL) != GOOGLE_DISCOVERY_URL:
        issues.append("GOOGLE_DISCOVERY_URL: fora de local, o login é sempre o do Google")
    if not present.get("APP_URL", "https://").startswith("https://"):
        issues.append("APP_URL: fora de local, precisa ser https (o cookie de sessão é Secure)")
    if present.get("YOUTUBE_API_URL", YOUTUBE_API_URL) != YOUTUBE_API_URL:
        issues.append("YOUTUBE_API_URL: fora de local, a busca é sempre a do YouTube")
    if present.get("AUTH_SECRET") == DEV_AUTH_SECRET:
        issues.append("AUTH_SECRET: o valor de desenvolvimento não vale fora de local")
    return issues


def parse_settings(source: Mapping[str, str]) -> Settings:
    """Valida o ambiente e lista todos os problemas de uma vez.

    Valor vazio conta como ausente: os arquivos `env/` deixam vazio o que o deploy injeta.
    """
    present = {key: value for key, value in source.items() if value.strip() != ""}
    issues: list[str] = []
    settings: Settings | None = None
    try:
        settings = Settings.model_validate(present)
    except ValidationError as error:
        issues = [_describe(dict(item)) for item in error.errors()]
    issues += _raw_issues(present)
    if settings is None or issues:
        raise InvalidSettingsError(issues)
    return settings


def parse_database_url(source: Mapping[str, str]) -> str:
    """Só a URL do banco, com a mesma regra da API: as migrations não precisam do resto."""
    url = source.get("DATABASE_URL", "").strip()
    if not url:
        raise InvalidSettingsError(["DATABASE_URL: obrigatória"])
    try:
        return _check_database_url(url)
    except ValueError as error:
        raise InvalidSettingsError([f"DATABASE_URL: {error}"]) from None
