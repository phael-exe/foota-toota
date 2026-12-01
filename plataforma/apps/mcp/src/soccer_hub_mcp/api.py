"""O cliente das rotas de futebol da API: o único caminho do MCP até os dados."""

from typing import Any

import httpx2
from fastmcp.exceptions import ToolError

# Bem abaixo dos 30 s que o agente dá a cada ferramenta: a API responde em milissegundos.
TEMPO_LIMITE_SEGUNDOS = 10.0


class ClienteDaApi:
    def __init__(self, base_url: str, transporte: httpx2.AsyncBaseTransport | None = None) -> None:
        # Sem proxy nem redirect do ambiente: o destino é só a API configurada.
        self._http = httpx2.AsyncClient(
            base_url=base_url.rstrip("/") + "/api/futebol",
            timeout=TEMPO_LIMITE_SEGUNDOS,
            trust_env=False,
            follow_redirects=False,
            transport=transporte,
        )

    async def ler(self, caminho: str, params: dict[str, Any] | None = None) -> Any:
        """A resposta em JSON. Erro da API vira `ToolError`, com mensagem que o modelo entende."""
        filtrados = {k: v for k, v in (params or {}).items() if v is not None}
        try:
            resposta = await self._http.get(caminho, params=filtrados)
        except httpx2.HTTPError:
            raise ToolError("a API de dados não respondeu; tente de novo em instantes") from None
        if resposta.status_code == httpx2.codes.NOT_FOUND:
            raise ToolError(resposta.json().get("detail", "não encontrado"))
        if resposta.status_code == httpx2.codes.UNPROCESSABLE_CONTENT:
            raise ToolError("parâmetro inválido para esta ferramenta; confira o formato")
        if resposta.is_error:
            raise ToolError(f"a API de dados respondeu {resposta.status_code}")
        return resposta.json()

    async def fechar(self) -> None:
        await self._http.aclose()
