import logging
import os
from collections.abc import AsyncIterator, Iterator, Mapping
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
import structlog
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from soccer_hub_api.main import create_app
from soccer_hub_api.settings import Settings

from .fake_google import FakeGoogle, serve

API_DIR = Path(__file__).resolve().parents[1]
DEFAULT_TEST_URL = "postgresql+psycopg://soccer_hub:soccer_hub@localhost:5432/soccer_hub_test"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(autouse=True)
def restore_logging() -> Iterator[None]:
    """O configure_logging troca o handler da raiz; sem restaurar, ele vaza para o próximo teste."""
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    yield
    root.handlers, root.level = handlers, level
    structlog.reset_defaults()


def resolve_test_database_url(environ: Mapping[str, str]) -> str:
    """Recusa qualquer banco cujo nome não termine em _test: os testes apagam o que encontram."""
    url = environ.get("DATABASE_URL_TEST") or DEFAULT_TEST_URL
    name = make_url(url).database or ""
    if not name.endswith("_test"):
        raise RuntimeError(f"DATABASE_URL_TEST aponta para '{name}', que não termina em _test")
    return url


@pytest.fixture(scope="session")
def database_url() -> str:
    return resolve_test_database_url(os.environ)


def alembic_config(url: str) -> Config:
    config = Config(str(API_DIR / "alembic.ini"))
    # O .ini interpola "%": uma senha com % quebraria a leitura sem o escape.
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    config.attributes["configure_logger"] = False
    return config


@pytest.fixture(scope="session")
def migrated_database(database_url: str) -> Iterator[str]:
    """O banco de teste do zero até a última migration, uma vez por sessão."""
    config = alembic_config(database_url)
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    yield database_url


def settings_for(database_url: str, **overrides: str) -> Settings:
    return Settings.model_validate(
        {
            "APP_ENV": "local",
            "LOG_LEVEL": "warning",
            "DATABASE_URL": database_url,
            "APP_URL": "http://localhost:3000",
            "AUTH_SECRET": "teste-" + "x" * 32,
            "GOOGLE_CLIENT_ID": "cliente-de-teste",
            "GOOGLE_CLIENT_SECRET": "segredo-de-teste",
            **overrides,
        }
    )


@pytest.fixture
async def client(migrated_database: str) -> AsyncIterator[AsyncClient]:
    app = create_app(settings_for(migrated_database))
    async with running(app) as http:
        yield http


class running:
    """Roda o lifespan do app (o ASGITransport do httpx não roda) e entrega um cliente HTTP."""

    def __init__(self, app: FastAPI) -> None:
        self.app = app
        self._lifespan = app.router.lifespan_context(app)

    async def __aenter__(self) -> AsyncClient:
        await self._lifespan.__aenter__()
        self._client = AsyncClient(transport=ASGITransport(app=self.app), base_url="http://test")
        return self._client

    async def __aexit__(self, *exc: object) -> None:
        await self._client.aclose()
        await self._lifespan.__aexit__(None, None, None)


APP_URL = "http://localhost:3000"


@pytest.fixture(scope="session")
def fake_google() -> Iterator[FakeGoogle]:
    fake = FakeGoogle()
    server = serve(fake)
    yield fake
    server.should_exit = True


@pytest.fixture
def google(fake_google: FakeGoogle, migrated_database: str) -> FakeGoogle:
    engine = create_engine(migrated_database)
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE users CASCADE"))
    engine.dispose()
    fake_google.reset()
    return fake_google


@pytest.fixture
async def api(google: FakeGoogle, migrated_database: str) -> AsyncIterator[AsyncClient]:
    settings = settings_for(
        migrated_database, APP_URL=APP_URL, GOOGLE_DISCOVERY_URL=google.discovery_url
    )
    async with running(create_app(settings)) as http:
        yield http


async def sign_in(api: AsyncClient, app_url: str = APP_URL) -> httpx.Response:
    """O caminho do navegador: API → provedor → callback da API. Devolve a resposta do callback."""
    start = await api.get("/api/auth/login")
    assert start.status_code == 302
    async with httpx.AsyncClient() as browser:
        approved = await browser.get(start.headers["location"])
    callback = urlsplit(approved.headers["location"])
    assert f"{callback.scheme}://{callback.netloc}{callback.path}" == f"{app_url}/api/auth/callback"
    params = {key: values[0] for key, values in parse_qs(callback.query).items()}
    return await api.get("/api/auth/callback", params=params)


def query(database_url: str, sql: str) -> list:
    engine = create_engine(database_url)
    with engine.connect() as connection:
        rows = list(connection.execute(text(sql)).all())
    engine.dispose()
    return rows
