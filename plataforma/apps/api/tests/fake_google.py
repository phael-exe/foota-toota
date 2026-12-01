"""Um provedor OIDC falso, por HTTP, no lugar do Google nos testes.

Fala o mesmo protocolo (discovery, authorize, token com ID token RS256, JWKS e PKCE S256), então
o código de login da API roda inteiro, sem atalhos. Cada teste pode estragar uma parte do token
para provar que a API recusa.
"""

import base64
import hashlib
import secrets
import threading
import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import parse_qsl, urlencode

import uvicorn
from joserfc import jwt
from joserfc.jwk import RSAKey
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, RedirectResponse
from starlette.routing import Route

CLIENT_ID = "cliente-de-teste"
CLIENT_SECRET = "segredo-de-teste"


@dataclass
class FakeGoogle:
    base_url: str = ""
    key: RSAKey = field(default_factory=lambda: RSAKey.generate_key(2048, parameters={"kid": "k1"}))
    profile: dict[str, Any] = field(default_factory=dict)
    # Estragos aplicados ao próximo ID token, para os testes de recusa.
    tamper: dict[str, Any] = field(default_factory=dict)
    sign_with: RSAKey | None = None
    codes: dict[str, dict[str, str]] = field(default_factory=dict)

    @property
    def discovery_url(self) -> str:
        return f"{self.base_url}/.well-known/openid-configuration"

    def reset(self, **profile: Any) -> None:
        self.profile = {
            "sub": f"google-{secrets.token_hex(4)}",
            "email": "torcedor@example.com",
            "email_verified": True,
            "name": "Torcedor de Teste",
            "picture": "https://example.com/foto.png",
            **profile,
        }
        self.tamper = {}
        self.sign_with = None

    async def discovery(self, _request: Request) -> JSONResponse:
        return JSONResponse(
            {
                "issuer": self.base_url,
                "authorization_endpoint": f"{self.base_url}/authorize",
                "token_endpoint": f"{self.base_url}/token",
                "jwks_uri": f"{self.base_url}/jwks",
                "response_types_supported": ["code"],
                "id_token_signing_alg_values_supported": ["RS256"],
                "code_challenge_methods_supported": ["S256"],
            }
        )

    async def authorize(self, request: Request) -> RedirectResponse:
        params = request.query_params
        code = secrets.token_urlsafe(16)
        self.codes[code] = {
            "nonce": params.get("nonce", ""),
            "challenge": params.get("code_challenge", ""),
            "redirect_uri": params["redirect_uri"],
        }
        query = urlencode({"code": code, "state": params["state"]})
        return RedirectResponse(f"{params['redirect_uri']}?{query}", status_code=302)

    async def token(self, request: Request) -> JSONResponse:
        form = dict(parse_qsl((await request.body()).decode()))
        expected = base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
        if request.headers.get("authorization") != f"Basic {expected}":
            return JSONResponse({"error": "invalid_client"}, status_code=401)
        grant = self.codes.pop(form.get("code", ""), None)
        if grant is None:
            return JSONResponse({"error": "invalid_grant"}, status_code=400)
        verifier = form.get("code_verifier", "")
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
            .rstrip(b"=")
            .decode()
        )
        if not verifier or challenge != grant["challenge"]:
            return JSONResponse({"error": "invalid_grant", "error_description": "pkce"}, 400)

        now = int(time.time())
        claims = {
            "iss": self.base_url,
            "aud": CLIENT_ID,
            "iat": now,
            "exp": now + 3600,
            "nonce": grant["nonce"],
            **self.profile,
            **self.tamper,
        }
        id_token = jwt.encode({"alg": "RS256", "kid": "k1"}, claims, self.sign_with or self.key)
        return JSONResponse(
            {
                "access_token": "acesso",
                "token_type": "Bearer",
                "expires_in": 3600,
                "id_token": id_token,
            }
        )

    async def jwks(self, _request: Request) -> JSONResponse:
        return JSONResponse({"keys": [self.key.as_dict(private=False)]})

    def app(self) -> Starlette:
        return Starlette(
            routes=[
                Route("/.well-known/openid-configuration", self.discovery),
                Route("/authorize", self.authorize),
                Route("/token", self.token, methods=["POST"]),
                Route("/jwks", self.jwks),
            ]
        )


def serve(fake: FakeGoogle, port: int = 0) -> uvicorn.Server:
    """Sobe o provedor falso numa thread; devolve o servidor já escutando."""
    config = uvicorn.Config(
        fake.app(), host="127.0.0.1", port=port, log_config=None, access_log=False
    )
    server = uvicorn.Server(config)
    threading.Thread(target=server.run, daemon=True).start()
    deadline = time.monotonic() + 10
    while not server.started:
        if time.monotonic() > deadline:
            raise RuntimeError("o provedor OIDC falso não subiu")
        time.sleep(0.05)
    bound = server.servers[0].sockets[0].getsockname()[1]
    fake.base_url = f"http://127.0.0.1:{bound}"
    return server


if __name__ == "__main__":
    # Para o E2E: `python tests/fake_google.py <porta>` sobe o provedor e fica no ar.
    import sys

    fake = FakeGoogle()
    fake.reset()
    serve(fake, port=int(sys.argv[1]))
    threading.Event().wait()
