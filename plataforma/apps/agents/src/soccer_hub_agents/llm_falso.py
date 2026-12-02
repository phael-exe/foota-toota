"""Um LLM falso no formato da Messages API da Anthropic (o outro lado do `ChatAnthropic`) e no da
Chat Completions da OpenAI (o do `ChatOpenAI`, a reserva do ADR 0012).

Serve aos testes, ao E2E e ao desenvolvimento sem gastar crédito, com o cliente de verdade do
LangChain conversando por HTTP. Na primeira volta ele pede `versao_dos_dados`; na segunda, responde
com a data que a ferramenta trouxe. É a prova de que o caminho modelo → MCP → API funcionou. A
resposta nunca repete o texto de quem pergunta.

Marcas na pergunta mudam o comportamento, para os testes: `[erro]` responde 500 nos dois, e
`[sem ferramenta]` responde direto, sem chamar nada. `[erro-claude]` derruba só o Claude, e
`[erro-claude-na-volta]` só a segunda volta dele (depois da ferramenta), para a OpenAI assumir no
meio do run.

O filtro dos guardrails (`agent/filtro.py`) também fala com ele: o classificador recebe
`permitido`, ou o rótulo da marca `[rotulo:criacao]`; a moderação marca a categoria de
`[moderacao:self-harm]` e libera o resto.

A Anthropic fica em `/v1/messages`, e o Claude no Vertex AI (ADR 0019) no endereço do modelo,
`/v1/projects/{projeto}/locations/{regiao}/publishers/anthropic/models/{modelo}:rawPredict` (ou
`:streamRawPredict`), com o mesmo corpo sem o `model`; a OpenAI, em `/openai/v1/chat/completions`
e `/openai/v1/moderations`.
"""

import json
import re
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse

FERRAMENTA = "versao_dos_dados"
VIDEO = "buscar_video"
PEDACOS = 3
# O sistema do classificador (`agent/filtro.py`) começa assim.
FILTRO = "Você é o filtro de entrada"
ROTULO = re.compile(r"\[rotulo:([a-z_]+)\]")
MENSAGEM = re.compile(r"<mensagem>(.*?)</mensagem>", re.DOTALL)
MODERADO = re.compile(r"\[moderacao:([a-z/-]+)\]")
CATEGORIAS_DA_MODERACAO = (
    "harassment",
    "harassment/threatening",
    "hate",
    "hate/threatening",
    "illicit",
    "illicit/violent",
    "self-harm",
    "self-harm/intent",
    "self-harm/instructions",
    "sexual",
    "sexual/minors",
    "violence",
    "violence/graphic",
)


def _sse(tipo: str, dados: dict[str, Any]) -> str:
    return f"event: {tipo}\ndata: {json.dumps({'type': tipo, **dados})}\n\n"


def _ultima_pergunta(mensagens: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
    """O último texto do usuário e os resultados de ferramenta que vieram com ele. Perguntas
    seguidas chegam juntas numa mensagem só (a API alterna os papéis): vale o último bloco."""
    ultima = mensagens[-1]["content"] if mensagens else ""
    if isinstance(ultima, str):
        return ultima, []
    textos = [b.get("text", "") for b in ultima if b.get("type") == "text"]
    return (textos[-1] if textos else ""), [b for b in ultima if b.get("type") == "tool_result"]


def _tem_marca(corpo: dict[str, Any], marca: str) -> bool:
    """A marca em qualquer ponto da conversa: na segunda volta, a pergunta já não é a última."""
    return marca in json.dumps(corpo.get("messages", []), ensure_ascii=False)


def _pergunta_openai(mensagens: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
    """O último texto do usuário e os resultados de ferramenta que vieram depois dele."""
    resultados: list[dict[str, Any]] = []
    for mensagem in reversed(mensagens):
        if mensagem.get("role") == "tool":
            resultados.insert(0, mensagem)
        elif mensagem.get("role") == "user":
            conteudo = mensagem.get("content")
            if isinstance(conteudo, list):
                conteudo = " ".join(b.get("text", "") for b in conteudo if isinstance(b, dict))
            return str(conteudo or ""), resultados
    return "", resultados


def _escolher(pergunta: str, ferramentas: list[str | None]) -> tuple[str, dict[str, Any]] | None:
    """A ferramenta que o modelo falso chama na primeira volta, com os argumentos dela."""
    if "[sem ferramenta]" in pergunta:
        return None
    if "[video]" in pergunta and VIDEO in ferramentas:
        return VIDEO, {"busca": "Flamengo notícias", "recentes": True}
    if FERRAMENTA in ferramentas:
        return FERRAMENTA, {}
    return None


def _resposta(resultados: list[dict[str, Any]]) -> str:
    conteudo = resultados[0].get("content") if resultados else None
    if isinstance(conteudo, list):
        conteudo = " ".join(b.get("text", "") for b in conteudo if isinstance(b, dict))
    try:
        dados = json.loads(conteudo or "{}")
    except (TypeError, ValueError):
        dados = {}
    exportada = dados.get("exportada_em", "") if isinstance(dados, dict) else ""
    video = dados.get("video") if isinstance(dados, dict) else None
    if isinstance(video, dict):
        return f"Resposta de teste: achei o vídeo {video.get('titulo', '')}."
    if exportada:
        return f"Resposta de teste: os dados são da exportação de {exportada[:10]}."
    return "Resposta de teste: consultei os dados da plataforma."


def _do_filtro(corpo: dict[str, Any]) -> bool:
    sistema = corpo.get("system") or ""
    if isinstance(sistema, list):
        sistema = " ".join(b.get("text", "") for b in sistema if isinstance(b, dict))
    return str(sistema).startswith(FILTRO)


def _classificacao(corpo: dict[str, Any], pergunta: str) -> Response:
    """O rótulo do classificador, sem streaming: o filtro chama o modelo com `ainvoke`. Vale a
    marca da pergunta atual; a anterior (`<mensagem_anterior>`) é só contexto."""
    atual = MENSAGEM.search(pergunta)
    rotulo = ROTULO.search(atual.group(1) if atual else pergunta)
    texto = rotulo.group(1) if rotulo else "permitido"
    mensagem = {
        "id": "msg_filtro",
        "type": "message",
        "role": "assistant",
        "model": corpo.get("model"),
        "content": [{"type": "text", "text": texto}],
        "stop_reason": "end_turn",
        "stop_sequence": None,
        "usage": {"input_tokens": 300, "output_tokens": 2},
    }
    return JSONResponse(mensagem)


def criar_llm_falso() -> APIRouter:
    router = APIRouter()

    @router.post("/v1/messages")
    async def mensagens(request: Request) -> Response:
        return _responder(await request.json())

    @router.post("/v1/projects/{projeto}/locations/{regiao}/publishers/anthropic/models/{alvo}")
    async def vertex(projeto: str, regiao: str, alvo: str, request: Request) -> Response:
        modelo, _, metodo = alvo.partition(":")
        corpo = await request.json()
        # O cliente do Vertex tira o `model` do corpo (vai no endereço), põe a versão da API do
        # Vertex e escolhe o método pelo streaming.
        esperado = "streamRawPredict" if corpo.get("stream") else "rawPredict"
        versao = str(corpo.get("anthropic_version", ""))
        if metodo != esperado or "model" in corpo or not versao.startswith("vertex-"):
            erro = {"type": "invalid_request_error", "message": "pedido fora do formato do Vertex"}
            return JSONResponse({"type": "error", "error": erro}, status_code=400)
        return _responder({**corpo, "model": modelo})

    router.include_router(_rota_da_openai())
    return router


def _responder(corpo: dict[str, Any]) -> Response:
    """A resposta da Messages API, a mesma pela Anthropic e pelo Vertex AI."""
    pergunta, resultados = _ultima_pergunta(corpo.get("messages", []))
    if _do_filtro(corpo):
        return _classificacao(corpo, pergunta)
    na_volta = bool(resultados) and _tem_marca(corpo, "[erro-claude-na-volta]")
    if "[erro]" in pergunta or _tem_marca(corpo, "[erro-claude]") or na_volta:
        erro = {"type": "api_error", "message": "falha simulada"}
        return JSONResponse({"type": "error", "error": erro}, status_code=500)
    nomes = [t.get("name") for t in corpo.get("tools", [])]
    escolha = None if resultados else _escolher(pergunta, nomes)
    # Com o cache marcado, a segunda volta do mesmo run lê o que a primeira criou.
    em_cache = 1000 if resultados else 0
    uso = {
        "input_tokens": 200,
        "output_tokens": 20,
        "cache_read_input_tokens": em_cache,
        "cache_creation_input_tokens": 0 if resultados else 1000,
    }

    async def gerar() -> AsyncIterator[str]:
        mensagem = {
            "id": "msg_falso",
            "type": "message",
            "role": "assistant",
            "model": corpo.get("model"),
            "content": [],
            "stop_reason": None,
            "stop_sequence": None,
            "usage": {**uso, "output_tokens": 0},
        }
        yield _sse("message_start", {"message": mensagem})
        if escolha:
            nome, entrada = escolha
            bloco = {"type": "tool_use", "id": "toolu_falso", "name": nome, "input": {}}
            yield _sse("content_block_start", {"index": 0, "content_block": bloco})
            delta = {"type": "input_json_delta", "partial_json": json.dumps(entrada)}
            yield _sse("content_block_delta", {"index": 0, "delta": delta})
            parada = "tool_use"
        else:
            bloco = {"type": "text", "text": ""}
            yield _sse("content_block_start", {"index": 0, "content_block": bloco})
            texto = _resposta(resultados)
            tamanho = -(-len(texto) // PEDACOS)
            for inicio in range(0, len(texto), tamanho):
                delta = {"type": "text_delta", "text": texto[inicio : inicio + tamanho]}
                yield _sse("content_block_delta", {"index": 0, "delta": delta})
            parada = "end_turn"
        yield _sse("content_block_stop", {"index": 0})
        # O uso completo vem no message_delta, como na API de verdade (o LangChain lê dele).
        yield _sse("message_delta", {"delta": {"stop_reason": parada}, "usage": uso})
        yield _sse("message_stop", {})

    return StreamingResponse(gerar(), media_type="text/event-stream")


def _rota_da_openai() -> APIRouter:
    router = APIRouter()

    @router.post("/openai/v1/moderations")
    async def moderacao(request: Request) -> Response:
        corpo = await request.json()
        marcadas = set(MODERADO.findall(str(corpo.get("input", ""))))
        categorias = {c: c in marcadas for c in CATEGORIAS_DA_MODERACAO}
        resultado = {
            "flagged": bool(marcadas),
            "categories": categorias,
            "category_scores": {c: 0.99 if v else 0.0 for c, v in categorias.items()},
            "category_applied_input_types": {c: ["text"] for c in CATEGORIAS_DA_MODERACAO},
        }
        return JSONResponse(
            {"id": "modr_falso", "model": corpo.get("model"), "results": [resultado]}
        )

    @router.post("/openai/v1/chat/completions")
    async def completions(request: Request) -> Response:
        corpo = await request.json()
        pergunta, resultados = _pergunta_openai(corpo.get("messages", []))
        if _tem_marca(corpo, "[erro]"):
            erro = {"message": "falha simulada", "type": "server_error"}
            return JSONResponse({"error": erro}, status_code=500)
        funcoes = [t.get("function", {}).get("name") for t in corpo.get("tools") or []]
        escolha = None if resultados else _escolher(pergunta, funcoes)

        def pedaco(delta: dict[str, Any], parada: str | None = None) -> str:
            chunk = {
                "id": "chatcmpl_falso",
                "object": "chat.completion.chunk",
                "model": corpo.get("model"),
                "choices": [{"index": 0, "delta": delta, "finish_reason": parada}],
            }
            return f"data: {json.dumps(chunk)}\n\n"

        async def gerar() -> AsyncIterator[str]:
            yield pedaco({"role": "assistant", "content": ""})
            if escolha:
                nome, entrada = escolha
                ferramenta = {"name": nome, "arguments": ""}
                chamada = {
                    "index": 0,
                    "id": "call_falso",
                    "type": "function",
                    "function": ferramenta,
                }
                yield pedaco({"tool_calls": [chamada]})
                argumentos = {"index": 0, "function": {"arguments": json.dumps(entrada)}}
                yield pedaco({"tool_calls": [argumentos]})
                parada = "tool_calls"
            else:
                texto = _resposta([{"content": r.get("content")} for r in resultados])
                tamanho = -(-len(texto) // PEDACOS)
                for inicio in range(0, len(texto), tamanho):
                    yield pedaco({"content": texto[inicio : inicio + tamanho]})
                parada = "stop"
            yield pedaco({}, parada)
            yield "data: [DONE]\n\n"

        return StreamingResponse(gerar(), media_type="text/event-stream")

    return router
