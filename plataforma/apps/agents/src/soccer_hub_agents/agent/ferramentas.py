"""As ferramentas do MCP como ferramentas do LangChain: o único caminho do agente até os dados.

O cliente é o do próprio FastMCP. O `langchain-mcp-adapters` trava o `mcp` abaixo da 2, e o FastMCP
4 exige a 2 (ADR 0011).
"""

import json
from collections.abc import Awaitable, Callable
from typing import Any

from fastmcp import Client
from langchain_core.tools import BaseTool, StructuredTool, ToolException

# Por chamada de ferramenta: o MCP lê a API, que responde em milissegundos.
TEMPO_LIMITE_SEGUNDOS = 30.0


Token = Callable[[], Awaitable[str | None]]


async def carregar_ferramentas(url: str, token: Token) -> list[BaseTool]:
    """Lista as ferramentas do MCP. `token` dá o cabeçalho de autorização de cada pedido (no Cloud
    Run, o ID token do serviço do MCP; em local, nenhum)."""
    async with Client(url, auth=await token()) as cliente:
        descritas = await cliente.list_tools()
    return [_ferramenta(url, token, d.name, d.description or "", d.input_schema) for d in descritas]


def _ferramenta(
    url: str, token: Token, nome: str, descricao: str, esquema: dict[str, Any]
) -> BaseTool:
    async def chamar(**argumentos: Any) -> str:
        # Um cliente por chamada: o MCP é sem estado, e cada pedido vai a qualquer instância.
        async with Client(url, auth=await token()) as cliente:
            resultado = await cliente.call_tool(
                nome, argumentos, timeout=TEMPO_LIMITE_SEGUNDOS, raise_on_error=False
            )
        texto = resultado.content[0].text if resultado.content else ""  # pyright: ignore[reportAttributeAccessIssue]
        if resultado.is_error:
            # O erro volta ao modelo como texto (handle_tool_error), e ele decide o que fazer.
            raise ToolException(texto or f"a ferramenta {nome} falhou")
        if resultado.structured_content is not None:
            return json.dumps(resultado.structured_content, ensure_ascii=False)
        return texto

    return StructuredTool(
        name=nome,
        description=descricao,
        args_schema=esquema,
        coroutine=chamar,
        handle_tool_error=True,
    )
