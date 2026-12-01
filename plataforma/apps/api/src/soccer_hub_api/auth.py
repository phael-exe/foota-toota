"""Login com Google (OIDC) e a sessão da plataforma (ADR 0004).

A API conduz o fluxo inteiro: o navegador só segue redirecionamentos e guarda um cookie com um
token aleatório. O banco guarda o hash desse token; sair apaga a sessão.
"""

import hashlib
import re
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

import httpx2
import structlog
from authlib.integrations.starlette_client import OAuth, OAuthError
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from joserfc.errors import JoseError
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import async_sessionmaker

from soccer_hub_api.futebol.normalizar import resumo_do_time
from soccer_hub_api.models import LoginSession, User
from soccer_hub_api.paths import API_PREFIX
from soccer_hub_api.settings import Settings
from soccer_hub_domain.futebol import TimeResumo

logger = structlog.get_logger("soccer_hub_api.auth")

SESSION_COOKIE = "soccer_hub_session"
# Cookie temporário, assinado, com o state, o nonce e o PKCE do login em andamento.
LOGIN_COOKIE = "soccer_hub_login"
LOGIN_COOKIE_MAX_AGE_SECONDS = 600
CALLBACK_PATH = f"{API_PREFIX}/auth/callback"
# Para onde voltar depois do login: só um caminho deste site (nada de "//outro.site" nem esquema).
VOLTAR = re.compile(r"/(?![/\\])[A-Za-z0-9/_\-]{0,120}")

router = APIRouter(prefix=f"{API_PREFIX}/auth", tags=["auth"])


class Me(BaseModel):
    id: uuid.UUID
    email: str
    name: str
    picture_url: str | None
    # Nulo também quando o time escolhido saiu das ligas da plataforma.
    time_do_coracao: TimeResumo | None
    # Se o e-mail está na lista do chat (CHAT_EMAILS_PERMITIDOS): a tela diz antes de perguntar.
    chat_liberado: bool


def build_oauth(settings: Settings) -> OAuth:
    oauth = OAuth()
    oauth.register(
        "google",
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET.get_secret_value(),
        server_metadata_url=settings.GOOGLE_DISCOVERY_URL,
        client_kwargs={"scope": "openid email profile", "code_challenge_method": "S256"},
    )
    return oauth


def secure_cookies(settings: Settings) -> bool:
    return settings.APP_URL.startswith("https://")


def _hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def _settings(request: Request) -> Settings:
    return request.app.state.settings


def _db(request: Request) -> async_sessionmaker:
    return request.app.state.sessionmaker


def _login_failed(settings: Settings, reason: str) -> RedirectResponse:
    # O motivo pode vir de ?error= na URL, que qualquer um monta: só letras e _, e curto.
    logger.warning("login recusado", reason=re.sub(r"[^a-z_:]", "", reason.lower())[:60])
    return RedirectResponse(f"{settings.APP_URL}/?login=falhou", status.HTTP_303_SEE_OTHER)


@router.get("/login", include_in_schema=False)
async def login(request: Request) -> Response:
    settings = _settings(request)
    google = request.app.state.oauth.google
    voltar = request.query_params.get("voltar", "")
    request.session["voltar"] = voltar if VOLTAR.fullmatch(voltar) else "/"
    try:
        return await google.authorize_redirect(request, f"{settings.APP_URL}{CALLBACK_PATH}")
    except (httpx2.HTTPError, ValueError):
        return _login_failed(settings, "provedor_indisponivel")


async def _id_token_rules(google: Any, settings: Settings) -> dict[str, Any]:
    # Sem estas opções, o Authlib confere o emissor mas não a audiência (o OIDC exige as duas).
    # Um dict novo a cada login: o Authlib altera as opções que recebe.
    metadata = await google.load_server_metadata()
    return {
        "iss": {"essential": True, "values": [metadata["issuer"]]},
        "aud": {"essential": True, "value": settings.GOOGLE_CLIENT_ID},
    }


@router.get("/callback", include_in_schema=False)
async def callback(request: Request) -> Response:
    settings = _settings(request)
    google = request.app.state.oauth.google
    try:
        token = await google.authorize_access_token(
            request, claims_options=await _id_token_rules(google, settings)
        )
    except OAuthError as error:
        # O state ou a troca do code falharam: nada de sessão.
        return _login_failed(settings, f"oauth:{error.error}")
    except JoseError as error:
        # O ID token não passou: assinatura, emissor, audiência, nonce ou validade.
        return _login_failed(settings, f"id_token:{error.error}")
    except (httpx2.HTTPError, ValueError):
        # O Google não respondeu, ou respondeu algo que não é o protocolo.
        return _login_failed(settings, "provedor_indisponivel")

    claims = token.get("userinfo")
    if not claims:
        return _login_failed(settings, "sem_id_token")
    if claims.get("email_verified") is not True:
        return _login_failed(settings, "email_nao_verificado")

    raw_token = secrets.token_urlsafe(32)
    ttl = timedelta(hours=settings.SESSION_TTL_HOURS)
    previous = request.cookies.get(SESSION_COOKIE)
    async with _db(request)() as db, db.begin():
        # Entrar de novo encerra a sessão anterior deste navegador; e a limpeza das vencidas
        # acontece aqui, onde já há uma transação aberta.
        if previous:
            await db.execute(delete(LoginSession).where(LoginSession.token_hash == _hash(previous)))
        await db.execute(delete(LoginSession).where(LoginSession.expires_at <= datetime.now(UTC)))
        profile = {
            "email": claims["email"],
            "name": claims.get("name") or claims["email"],
            "picture_url": claims.get("picture"),
        }
        user_id = await db.scalar(
            insert(User)
            .values(google_sub=claims["sub"], **profile)
            .on_conflict_do_update(index_elements=[User.google_sub], set_=profile)
            .returning(User.id)
        )
        db.add(
            LoginSession(
                user_id=user_id, token_hash=_hash(raw_token), expires_at=datetime.now(UTC) + ttl
            )
        )
    logger.info("login", user_id=str(user_id))

    voltar = request.session.pop("voltar", "/")
    destino = voltar if isinstance(voltar, str) and VOLTAR.fullmatch(voltar) else "/"
    response = RedirectResponse(f"{settings.APP_URL}{destino}", status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        SESSION_COOKIE,
        raw_token,
        max_age=int(ttl.total_seconds()),
        httponly=True,
        secure=secure_cookies(settings),
        samesite="lax",
        path="/",
    )
    return response


async def current_user(request: Request) -> User:
    """A pessoa logada, ou 401. Sessão vencida ou apagada vale o mesmo que nenhuma."""
    raw_token = request.cookies.get(SESSION_COOKIE)
    if not raw_token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Não autenticado")
    async with _db(request)() as db:
        user = await db.scalar(
            select(User)
            .join(LoginSession, LoginSession.user_id == User.id)
            .where(
                LoginSession.token_hash == _hash(raw_token),
                LoginSession.expires_at > datetime.now(UTC),
            )
        )
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Não autenticado")
    return user


CurrentUser = Annotated[User, Depends(current_user)]


@router.get("/me", responses={status.HTTP_401_UNAUTHORIZED: {"description": "Não autenticado"}})
async def get_me(request: Request, user: CurrentUser) -> Me:
    """Quem está logado, com o time do coração."""
    time = None
    if user.time_do_coracao:
        detalhe = await request.app.state.futebol.atual().time(user.time_do_coracao)
        time = resumo_do_time(detalhe.time) if detalhe else None
    return Me(
        id=user.id,
        email=user.email,
        name=user.name,
        picture_url=user.picture_url,
        time_do_coracao=time,
        chat_liberado=user.email.strip().lower() in _settings(request).emails_do_chat,
    )


def exigir_a_mesma_origem(request: Request) -> None:
    """O SameSite=Lax já barra a escrita de outro site com o cookie; a origem é a segunda trava."""
    origin = request.headers.get("origin")
    if origin is not None and origin != _settings(request).APP_URL:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Origem não permitida")


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={status.HTTP_403_FORBIDDEN: {"description": "Origem não permitida"}},
)
async def logout(request: Request) -> Response:
    """Encerra a sessão: apaga no banco e limpa o cookie."""
    settings = _settings(request)
    exigir_a_mesma_origem(request)

    raw_token = request.cookies.get(SESSION_COOKIE)
    if raw_token:
        async with _db(request)() as db, db.begin():
            await db.execute(
                delete(LoginSession).where(LoginSession.token_hash == _hash(raw_token))
            )

    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    response.delete_cookie(
        SESSION_COOKIE, path="/", secure=secure_cookies(settings), httponly=True, samesite="lax"
    )
    return response
