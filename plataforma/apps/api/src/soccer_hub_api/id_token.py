"""O ID token para chamar um serviço privado do Cloud Run (ADR 0011).

Pedido ao metadata server da própria instância, com o público igual à URL do serviço chamado. Vale
uma hora; é renovado antes disso. Só existe no Cloud Run: em local, quem chama usa o token interno.
"""

import asyncio
import time
from collections.abc import Callable

import httpx2

METADATA = (
    "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/identity"
)
# O token vale 60 minutos: renovar aos 45 deixa folga para o relógio e para um run longo.
RENOVAR_APOS_SEGUNDOS = 45 * 60


class IdToken:
    def __init__(
        self,
        publico: str,
        *,
        transporte: httpx2.AsyncBaseTransport | None = None,
        relogio: Callable[[], float] = time.monotonic,
    ) -> None:
        self._publico = publico
        self._relogio = relogio
        self._http = httpx2.AsyncClient(transport=transporte, trust_env=False, timeout=5.0)
        self._token: str | None = None
        self._renovar_em = 0.0
        self._trava = asyncio.Lock()

    async def __call__(self) -> str:
        if self._token and self._relogio() < self._renovar_em:
            return self._token
        async with self._trava:
            if not (self._token and self._relogio() < self._renovar_em):
                resposta = await self._http.get(
                    METADATA,
                    params={"audience": self._publico},
                    headers={"Metadata-Flavor": "Google"},
                )
                resposta.raise_for_status()
                self._token = resposta.text.strip()
                self._renovar_em = self._relogio() + RENOVAR_APOS_SEGUNDOS
        return self._token
