"""Monta o app FastAPI da API."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import timedelta

import httpx2
import structlog
from fastapi import FastAPI
from fastapi.routing import APIRoute
from sqlalchemy.ext.asyncio import async_sessionmaker
from starlette.middleware.sessions import SessionMiddleware

from soccer_hub_api import auth, chat, conta, conversas, health, videos
from soccer_hub_api.access_log import AccessLogMiddleware
from soccer_hub_api.db import create_engine
from soccer_hub_api.futebol import rotas as futebol
from soccer_hub_api.futebol.carga import CargaDoFutebol
from soccer_hub_api.futebol.fonte import Recorte
from soccer_hub_api.futebol.memoria import RepositorioMemoria, aplicar_ao_vivo, montar
from soccer_hub_api.logger import configure_logging
from soccer_hub_api.paths import API_PREFIX
from soccer_hub_api.settings import Settings, parse_settings
from soccer_hub_api.youtube import ClienteDoYoutube


def operation_id(route: APIRoute) -> str:
    """O operationId do OpenAPI é o nome da função: vira o nome no cliente TypeScript gerado."""
    return route.name


def create_app(
    settings: Settings | None = None,
    *,
    transporte_dos_agentes: httpx2.AsyncBaseTransport | None = None,
    transporte_do_youtube: httpx2.AsyncBaseTransport | None = None,
) -> FastAPI:
    """Fábrica do app. Os testes passam `settings` (e, no chat, o transporte até os agentes e o até
    o YouTube); o uvicorn chama sem nada e lê o ambiente."""
    settings = settings or parse_settings(os.environ)
    configure_logging(settings)
    logger = structlog.get_logger("soccer_hub_api")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.engine = create_engine(settings.DATABASE_URL)
        app.state.sessionmaker = async_sessionmaker(app.state.engine, expire_on_commit=False)
        # Os dados de futebol carregam inteiros na subida: a API só fica pronta com eles.
        app.state.futebol = await _carga_do_futebol(settings)
        versao = await app.state.futebol.atual().versao()
        logger.info(
            "api iniciando",
            app_env=settings.APP_ENV,
            port=settings.PORT,
            dados=versao.versao,
            amostra=versao.amostra,
        )
        estado_do_chat = chat.iniciar(settings, transporte_dos_agentes)
        app.state.agentes = estado_do_chat["agentes"]
        app.state.cota_do_chat = estado_do_chat["cota_do_chat"]
        app.state.youtube = ClienteDoYoutube(settings, transporte_do_youtube)
        try:
            yield
        finally:
            await app.state.youtube.fechar()
            if app.state.agentes:
                await app.state.agentes.fechar()
            await app.state.engine.dispose()

    # A telemetria nativa do FastAPI fica toda desligada: tracing e métricas ligariam sozinhos com
    # qualquer provider global de OpenTelemetry, e os logs dela levam a mensagem e a pilha das
    # exceções. Quem liga isso é a configuração de OpenTelemetry da plataforma, quando existir.
    app = FastAPI(
        title="Smart Soccer Hub API",
        version="0.0.0",
        lifespan=lifespan,
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=None,
        openapi_url=f"{API_PREFIX}/openapi.json",
        generate_unique_id_function=operation_id,
        telemetry={"tracing": False, "metrics": False, "logs": False, "auto_configure": False},
    )
    app.state.settings = settings
    app.state.oauth = auth.build_oauth(settings)
    # Só o login em andamento usa este cookie (state, nonce e PKCE), restrito às rotas de auth.
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.AUTH_SECRET.get_secret_value(),
        session_cookie=auth.LOGIN_COOKIE,
        max_age=auth.LOGIN_COOKIE_MAX_AGE_SECONDS,
        path=f"{API_PREFIX}/auth",
        same_site="lax",
        https_only=auth.secure_cookies(settings),
    )
    app.add_middleware(AccessLogMiddleware)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(conta.router)
    app.include_router(chat.router)
    app.include_router(conversas.router)
    app.include_router(futebol.router)
    app.include_router(videos.router)
    return app


async def _carga_do_futebol(settings: Settings) -> CargaDoFutebol:
    recorte = Recorte(
        ocultas=settings.ligas_ocultas,
        temporada_minima=settings.FUTEBOL_TEMPORADA_MINIMA,
        noticias_por_idioma=settings.FUTEBOL_NOTICIAS_POR_IDIOMA,
    )
    fonte, agora = settings.FUTEBOL_FONTE, settings.FUTEBOL_AGORA
    reserva = False
    try:
        repositorio = RepositorioMemoria.carregar(fonte, recorte, agora=agora)
        if not await repositorio.ligas():
            raise ValueError("a fonte não tem nenhuma liga")
    except Exception as erro:
        # Sem isto, um bucket fora do ar, uma exportação ilegível ou vazia impediria a API de
        # subir (ou a faria subir sem nada).
        if fonte == settings.FUTEBOL_RESERVA:
            raise
        structlog.get_logger("soccer_hub_api.futebol").error(
            "dados de futebol indisponíveis na subida; a API sobe com a reserva",
            erro=type(erro).__name__,
            detalhe=str(erro)[:300],
        )
        repositorio = RepositorioMemoria.carregar(settings.FUTEBOL_RESERVA, recorte, agora=agora)
        reserva = True
    versao = await repositorio.versao()
    # A amostra é uma foto fixa: só o bucket recarrega (e a reserva, para voltar a ele).
    fixa = versao.amostra and not reserva
    minutos = 0 if fixa else settings.FUTEBOL_RECARGA_MINUTOS
    segundos = 0 if fixa else settings.FUTEBOL_AO_VIVO_SEGUNDOS
    return CargaDoFutebol(
        fonte,
        lambda: montar(fonte, recorte),
        repositorio,
        versao.versao,
        timedelta(minutes=minutos) if minutos else None,
        reserva=reserva,
        ao_vivo=timedelta(seconds=segundos) if segundos else None,
        sobrepor=aplicar_ao_vivo,
    )
