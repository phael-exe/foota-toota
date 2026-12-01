from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from httpx import AsyncClient
from joserfc.jwk import RSAKey
from sqlalchemy import create_engine, text

from soccer_hub_api.auth import LOGIN_COOKIE, SESSION_COOKIE
from soccer_hub_api.main import create_app

from .conftest import APP_URL, query, running, settings_for, sign_in
from .fake_google import FakeGoogle

pytestmark = pytest.mark.anyio


def session_cookie_header(response: httpx.Response) -> str:
    """Só o Set-Cookie da sessão: o callback também apaga o cookie temporário do login."""
    [header] = [
        value
        for value in response.headers.get_list("set-cookie")
        if value.startswith(f"{SESSION_COOKIE}=")
    ]
    return header.lower()


async def test_login_creates_the_user_and_a_session(
    api: AsyncClient, google: FakeGoogle, migrated_database: str
) -> None:
    response = await sign_in(api)

    assert response.status_code == 303
    assert response.headers["location"] == f"{APP_URL}/"
    me = await api.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["name"] == "Torcedor de Teste"
    assert me.json()["email"] == "torcedor@example.com"
    [(sub,)] = query(migrated_database, "SELECT google_sub FROM users")
    assert sub == google.profile["sub"]


async def test_the_session_cookie_is_httponly_lax_and_only_a_hash_is_stored(
    api: AsyncClient, migrated_database: str
) -> None:
    response = await sign_in(api)

    set_cookie = session_cookie_header(response)
    assert "httponly" in set_cookie
    assert "samesite=lax" in set_cookie
    assert "path=/" in set_cookie
    assert "secure" not in set_cookie  # http em local; em https o cookie vira Secure
    raw = api.cookies[SESSION_COOKIE]
    [(stored,)] = query(migrated_database, "SELECT encode(token_hash, 'escape') FROM sessions")
    assert raw not in stored


async def test_the_cookie_is_secure_when_the_site_is_https(
    google: FakeGoogle, migrated_database: str
) -> None:
    settings = settings_for(
        migrated_database,
        APP_URL="https://soccerhub.example",
        GOOGLE_DISCOVERY_URL=google.discovery_url,
    )
    async with running(create_app(settings)) as api:
        start = await api.get("/api/auth/login")
        assert "secure" in start.headers["set-cookie"].lower()
        api.base_url = httpx.URL("https://test")  # o cookie Secure só volta em https
        response = await sign_in(api, app_url="https://soccerhub.example")
    assert "secure" in session_cookie_header(response)


async def test_signing_in_again_updates_the_profile(
    api: AsyncClient, google: FakeGoogle, migrated_database: str
) -> None:
    await sign_in(api)
    google.profile["name"] = "Nome Novo"
    await sign_in(api)

    assert (await api.get("/api/auth/me")).json()["name"] == "Nome Novo"
    assert len(query(migrated_database, "SELECT id FROM users")) == 1


async def test_a_callback_with_a_forged_state_is_refused(api: AsyncClient) -> None:
    await api.get("/api/auth/login")
    response = await api.get("/api/auth/callback", params={"code": "x", "state": "forjado"})

    assert response.headers["location"] == f"{APP_URL}/?login=falhou"
    assert SESSION_COOKIE not in api.cookies


async def test_a_callback_without_the_login_cookie_is_refused(api: AsyncClient) -> None:
    start = await api.get("/api/auth/login")
    api.cookies.delete(LOGIN_COOKIE)
    async with httpx.AsyncClient() as browser:
        approved = await browser.get(start.headers["location"])
    params = parse_qs(urlsplit(approved.headers["location"]).query)
    response = await api.get("/api/auth/callback", params={k: v[0] for k, v in params.items()})

    assert response.headers["location"] == f"{APP_URL}/?login=falhou"


@pytest.mark.parametrize(
    "tamper",
    [
        {"aud": "outro-app"},
        {"aud": "outro-app", "azp": "cliente-de-teste"},
        {"azp": "outro-app"},
        {"iss": "https://impostor.example"},
        {"nonce": "outro-nonce"},
        {"exp": 1},
        {"email_verified": False},
    ],
    ids=["aud", "aud-com-azp", "azp", "iss", "nonce", "expirado", "email-nao-verificado"],
)
async def test_an_invalid_id_token_never_opens_a_session(
    api: AsyncClient, google: FakeGoogle, tamper: dict, migrated_database: str
) -> None:
    google.tamper = tamper
    response = await sign_in(api)

    assert response.headers["location"] == f"{APP_URL}/?login=falhou"
    assert query(migrated_database, "SELECT id FROM sessions") == []


async def test_a_token_signed_by_another_key_is_refused(
    api: AsyncClient, google: FakeGoogle, migrated_database: str
) -> None:
    google.sign_with = RSAKey.generate_key(2048, parameters={"kid": "k1"})
    response = await sign_in(api)

    assert response.headers["location"] == f"{APP_URL}/?login=falhou"
    assert query(migrated_database, "SELECT id FROM sessions") == []


async def test_me_without_a_session_is_401(api: AsyncClient) -> None:
    assert (await api.get("/api/auth/me")).status_code == 401


async def test_a_tampered_cookie_is_401(api: AsyncClient) -> None:
    await sign_in(api)
    api.cookies.set(SESSION_COOKIE, api.cookies[SESSION_COOKIE] + "x")
    assert (await api.get("/api/auth/me")).status_code == 401


async def test_an_expired_session_is_401(api: AsyncClient, migrated_database: str) -> None:
    await sign_in(api)
    engine = create_engine(migrated_database)
    with engine.begin() as connection:
        connection.execute(text("UPDATE sessions SET expires_at = now() - interval '1 second'"))
    engine.dispose()

    assert (await api.get("/api/auth/me")).status_code == 401


async def test_logout_deletes_the_session_and_clears_the_cookie(
    api: AsyncClient, migrated_database: str
) -> None:
    await sign_in(api)
    stolen = api.cookies[SESSION_COOKIE]

    response = await api.post("/api/auth/logout", headers={"origin": APP_URL})

    assert response.status_code == 204
    assert session_cookie_header(response).startswith(f'{SESSION_COOKIE}=""')
    assert query(migrated_database, "SELECT id FROM sessions") == []
    # Mesmo quem guardou o cookie antigo não entra mais.
    api.cookies.set(SESSION_COOKIE, stolen)
    assert (await api.get("/api/auth/me")).status_code == 401


async def test_logout_from_another_origin_is_403_and_keeps_the_session(api: AsyncClient) -> None:
    await sign_in(api)

    response = await api.post("/api/auth/logout", headers={"origin": "https://outro-site.example"})

    assert response.status_code == 403
    assert (await api.get("/api/auth/me")).status_code == 200


async def test_the_session_lasts_session_ttl_hours(
    api: AsyncClient, migrated_database: str
) -> None:
    response = await sign_in(api)

    assert f"max-age={168 * 3600}" in session_cookie_header(response)
    [(expires_at,)] = query(migrated_database, "SELECT expires_at FROM sessions")
    assert abs(expires_at - (datetime.now(UTC) + timedelta(hours=168))) < timedelta(minutes=1)


async def test_signing_in_again_ends_the_previous_session(api: AsyncClient) -> None:
    await sign_in(api)
    old = api.cookies[SESSION_COOKIE]
    await sign_in(api)

    api.cookies.set(SESSION_COOKIE, old)
    assert (await api.get("/api/auth/me")).status_code == 401


async def test_signing_in_clears_expired_sessions(api: AsyncClient, migrated_database: str) -> None:
    await sign_in(api)
    engine = create_engine(migrated_database)
    with engine.begin() as connection:
        connection.execute(text("UPDATE sessions SET expires_at = now() - interval '1 day'"))
    engine.dispose()
    api.cookies.clear()
    await sign_in(api)

    assert len(query(migrated_database, "SELECT id FROM sessions")) == 1


async def test_cancelling_at_google_is_a_failed_login(api: AsyncClient) -> None:
    start = await api.get("/api/auth/login")
    state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
    response = await api.get(
        "/api/auth/callback", params={"error": "access_denied", "state": state}
    )

    assert response.headers["location"] == f"{APP_URL}/?login=falhou"
    assert SESSION_COOKIE not in api.cookies


async def test_a_callback_cannot_be_replayed(api: AsyncClient) -> None:
    start = await api.get("/api/auth/login")
    async with httpx.AsyncClient() as browser:
        approved = await browser.get(start.headers["location"])
    params = {k: v[0] for k, v in parse_qs(urlsplit(approved.headers["location"]).query).items()}
    await api.get("/api/auth/callback", params=params)
    api.cookies.clear()

    replay = await api.get("/api/auth/callback", params=params)
    assert replay.headers["location"] == f"{APP_URL}/?login=falhou"


async def test_google_down_is_a_failed_login_not_a_500(migrated_database: str) -> None:
    offline = "http://127.0.0.1:1/.well-known/openid-configuration"
    settings = settings_for(migrated_database, GOOGLE_DISCOVERY_URL=offline)
    async with running(create_app(settings)) as api:
        response = await api.get("/api/auth/login")

    assert response.status_code == 303
    assert response.headers["location"] == f"{APP_URL}/?login=falhou"


async def test_logout_without_origin_or_cookie_still_works(api: AsyncClient) -> None:
    assert (await api.post("/api/auth/logout")).status_code == 204
    await sign_in(api)
    assert (await api.post("/api/auth/logout")).status_code == 204
    assert (await api.get("/api/auth/me")).status_code == 401


async def test_login_logs_carry_no_personal_data(
    google: FakeGoogle, migrated_database: str, capsys: pytest.CaptureFixture[str]
) -> None:
    settings = settings_for(
        migrated_database, LOG_LEVEL="debug", GOOGLE_DISCOVERY_URL=google.discovery_url
    )
    async with running(create_app(settings)) as api:
        await sign_in(api)
        await api.get("/api/auth/me")

    out = capsys.readouterr().out
    assert "login" in out
    assert google.profile["email"] not in out
    assert google.profile["name"] not in out
    assert "code_verifier" not in out
