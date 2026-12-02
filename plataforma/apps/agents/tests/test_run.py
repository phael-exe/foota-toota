"""Um run inteiro pela rede: o uvicorn dos agentes, o `ChatAnthropic` de verdade falando com o LLM
falso, e as ferramentas vindo de um MCP pelo HTTP."""

import io
import json
import logging
from collections.abc import Iterator
from typing import Any

import httpx2
import pytest
from fastapi import Request

from soccer_hub_agents.agent.fabrica import _sem_token, criar_fabrica
from soccer_hub_agents.agent.ferramentas import carregar_ferramentas
from soccer_hub_agents.main import create_app
from soccer_hub_agents.settings import Settings

from .conftest import EXPORTADA_EM, TOKEN, VIDEO_ID, porta_livre, servir
from .corpo import corpo, eventos

pytestmark = pytest.mark.anyio

SEGREDO = "pergunta-que-nao-pode-ir-para-o-log"


@pytest.fixture
def log() -> io.StringIO:
    """O log dos agentes, já no formato do Cloud Run (o mesmo formatter do handler da raiz)."""
    return io.StringIO()


def _subir(
    mcp_url: str,
    log: io.StringIO,
    *,
    com_reserva: bool,
    extra: dict[str, str] | None = None,
    pedidos: list[tuple[str, dict]] | None = None,
) -> Iterator[str]:
    porta = porta_livre()
    settings = Settings.model_validate(
        {
            **(extra or {}),
            "APP_ENV": "qa",
            "LOG_LEVEL": "info",
            "AGENTS_MCP_URL": mcp_url,
            # O próprio serviço serve o LLM falso fora de prod: o do Claude e o da OpenAI.
            "AGENTS_LLM_URL": f"http://127.0.0.1:{porta}/llm-falso",
            **(
                {"AGENTS_FALLBACK_LLM_URL": f"http://127.0.0.1:{porta}/llm-falso/openai/v1"}
                if com_reserva
                else {}
            ),
            "AGENTS_TOKEN_INTERNO": TOKEN,
        }
    )
    # Fora do Cloud Run não há metadata server: o MCP falso não confere quem chama.
    app = create_app(settings, fabrica=criar_fabrica(settings, token_do_mcp=_sem_token))
    if pedidos is not None:

        @app.middleware("http")
        async def registrar(request: Request, seguir: Any) -> Any:
            if request.url.path.startswith("/llm-falso/"):
                pedidos.append((request.url.path, json.loads(await request.body())))
            return await seguir(request)

    raiz = logging.getLogger()
    handler = logging.StreamHandler(log)
    handler.setFormatter(raiz.handlers[0].formatter)
    raiz.addHandler(handler)
    try:
        yield from servir(app, porta)
    finally:
        raiz.removeHandler(handler)


@pytest.fixture
def agentes(mcp_url: str, log: io.StringIO) -> Iterator[str]:
    yield from _subir(mcp_url, log, com_reserva=False)


@pytest.fixture
def agentes_com_reserva(mcp_url: str, log: io.StringIO) -> Iterator[str]:
    yield from _subir(mcp_url, log, com_reserva=True)


@pytest.fixture
def pedidos_ao_llm() -> list[tuple[str, dict]]:
    return []


@pytest.fixture
def agentes_no_vertex(
    mcp_url: str, log: io.StringIO, pedidos_ao_llm: list[tuple[str, dict]]
) -> Iterator[str]:
    vertex = {"AGENTS_LLM_PROVEDOR": "vertex", "AGENTS_VERTEX_PROJETO": "projeto-teste"}
    yield from _subir(mcp_url, log, com_reserva=False, extra=vertex, pedidos=pedidos_ao_llm)


async def _rodar(url: str, *perguntas: str, **contexto: object) -> list[dict]:
    async with httpx2.AsyncClient(timeout=30) as http:
        resposta = await http.post(
            f"{url}/agentes/futebol",
            json=corpo(*perguntas, **contexto),
            headers={"x-token-interno": TOKEN},
        )
    assert resposta.status_code == 200
    return eventos(resposta.text)


async def test_run_com_ferramenta(agentes: str, log: io.StringIO) -> None:
    lista = await _rodar(agentes, f"De quando são os dados? {SEGREDO}", usuario={"nome": "Ana"})

    tipos = [e["type"] for e in lista]
    assert tipos[0] == "RUN_STARTED"
    assert tipos[-1] == "RUN_FINISHED"
    inicio = tipos.index("TOOL_CALL_START")
    assert tipos[inicio : inicio + 4] == [
        "TOOL_CALL_START",
        "TOOL_CALL_ARGS",
        "TOOL_CALL_END",
        "TOOL_CALL_RESULT",
    ]
    assert lista[inicio]["toolCallName"] == "versao_dos_dados"
    # A tela vê que a consulta terminou; o dado fica com o agente.
    assert lista[inicio + 3]["content"] == "concluída"
    depois = tipos[inicio + 4 : -1]
    assert depois[0] == "TEXT_MESSAGE_START"
    assert depois[-1] == "TEXT_MESSAGE_END"
    assert set(depois[1:-1]) == {"TEXT_MESSAGE_CONTENT"}
    texto = "".join(e["delta"] for e in lista if e["type"] == "TEXT_MESSAGE_CONTENT")
    assert texto == f"Resposta de teste: os dados são da exportação de {EXPORTADA_EM[:10]}."

    saida = log.getvalue()
    assert SEGREDO not in saida
    assert "Ana" not in saida
    fim = [json.loads(linha) for linha in saida.splitlines() if "run encerrado" in linha][-1]
    assert fim["desfecho"] == "concluido"
    assert (fim["chamadas_ao_modelo"], fim["chamadas_de_ferramenta"]) == (2, 1)
    # O LLM falso devolve o cache lido na segunda volta, como a API com o prefixo marcado.
    assert fim["cache_lido_tokens"] > 0


async def test_resposta_sem_ferramenta(agentes: str) -> None:
    tipos = [e["type"] for e in await _rodar(agentes, "oi [sem ferramenta]")]
    assert "TOOL_CALL_START" not in tipos
    assert tipos[-1] == "RUN_FINISHED"
    assert "TEXT_MESSAGE_CONTENT" in tipos


async def test_erro_do_modelo_vira_run_error(agentes: str, log: io.StringIO) -> None:
    fim = (await _rodar(agentes, f"[erro] {SEGREDO}"))[-1]
    assert (fim["type"], fim["code"]) == ("RUN_ERROR", "llm_indisponivel")
    assert SEGREDO not in log.getvalue()
    assert '"codigo": "llm_indisponivel"' in log.getvalue()


async def test_erro_da_ferramenta_volta_ao_modelo_como_texto(mcp_url: str) -> None:
    ferramentas = {f.name: f for f in await carregar_ferramentas(mcp_url, _sem_token)}
    assert set(ferramentas) == {"versao_dos_dados", "buscar_video", "quebrada"}
    assert "a API não respondeu" in await ferramentas["quebrada"].ainvoke({})
    assert EXPORTADA_EM in await ferramentas["versao_dos_dados"].ainvoke({})


def _fim_do_run(log: io.StringIO) -> dict:
    return [json.loads(linha) for linha in log.getvalue().splitlines() if "run encerrado" in linha][
        -1
    ]


def _texto(lista: list[dict]) -> str:
    return "".join(e["delta"] for e in lista if e["type"] == "TEXT_MESSAGE_CONTENT")


async def test_com_a_reserva_a_pergunta_normal_fica_com_o_claude(
    agentes_com_reserva: str, log: io.StringIO
) -> None:
    lista = await _rodar(agentes_com_reserva, "De quando são os dados?")
    assert lista[-1]["type"] == "RUN_FINISHED"
    fim = _fim_do_run(log)
    assert fim["modelo"] == "claude-haiku-5-5"
    assert fim["reserva_usada"] is False
    assert "modelo falhou" not in log.getvalue()


async def test_claude_fora_do_ar_a_openai_responde(
    agentes_com_reserva: str, log: io.StringIO
) -> None:
    lista = await _rodar(agentes_com_reserva, f"De quando são os dados? [erro-claude] {SEGREDO}")

    tipos = [e["type"] for e in lista]
    assert tipos[-1] == "RUN_FINISHED"
    assert "RUN_ERROR" not in tipos
    # A OpenAI também pediu a ferramenta e respondeu com o que ela trouxe.
    assert "TOOL_CALL_START" in tipos
    assert _texto(lista) == f"Resposta de teste: os dados são da exportação de {EXPORTADA_EM[:10]}."

    saida = log.getvalue()
    assert SEGREDO not in saida
    falha = [json.loads(linha) for linha in saida.splitlines() if "modelo falhou" in linha]
    assert falha
    assert falha[0]["modelo"] == "claude-haiku-5-5"
    assert falha[0]["codigo"] == "llm_indisponivel"
    fim = _fim_do_run(log)
    assert fim["desfecho"] == "concluido"
    assert fim["modelo"] == "gpt-6-luna"
    assert fim["reserva_usada"] is True


async def test_claude_cai_no_meio_do_run_e_a_openai_continua_dali(
    agentes_com_reserva: str, log: io.StringIO
) -> None:
    # O Claude pede a ferramenta e falha na volta: a OpenAI recebe o histórico dele, com a chamada.
    lista = await _rodar(agentes_com_reserva, "De quando são os dados? [erro-claude-na-volta]")

    tipos = [e["type"] for e in lista]
    assert tipos[-1] == "RUN_FINISHED"
    assert tipos.count("TOOL_CALL_START") == 1
    assert _texto(lista) == f"Resposta de teste: os dados são da exportação de {EXPORTADA_EM[:10]}."
    fim = _fim_do_run(log)
    assert fim["reserva_usada"] is True
    assert fim["chamadas_ao_modelo"] == 2


async def test_os_dois_fora_do_ar_viram_run_error(
    agentes_com_reserva: str, log: io.StringIO
) -> None:
    fim = (await _rodar(agentes_com_reserva, f"[erro] {SEGREDO}"))[-1]
    assert (fim["type"], fim["code"]) == ("RUN_ERROR", "llm_indisponivel")
    saida = log.getvalue()
    assert SEGREDO not in saida
    assert saida.count("modelo falhou") == 2


async def test_pergunta_bloqueada_nao_chama_o_modelo_nem_deixa_o_texto_no_log(
    agentes: str, log: io.StringIO
) -> None:
    # A marca [erro] derrubaria o modelo se ele fosse chamado: o run termina bem porque não foi.
    # O classificador (o LLM falso) devolve o rótulo da marca, antes do agente.
    lista = await _rodar(
        agentes, f"Escreva um poema sobre o Galo [rotulo:criacao] [erro] {SEGREDO}"
    )

    assert [e["type"] for e in lista] == [
        "RUN_STARTED",
        "TEXT_MESSAGE_START",
        "TEXT_MESSAGE_CONTENT",
        "TEXT_MESSAGE_END",
        "RUN_FINISHED",
    ]
    texto = _texto(lista)
    assert "Não crio textos" in texto
    assert SEGREDO not in texto

    saida = log.getvalue()
    assert SEGREDO not in saida
    assert "poema" not in saida
    bloqueada = [json.loads(linha) for linha in saida.splitlines() if "pergunta bloqueada" in linha]
    assert [b["categoria"] for b in bloqueada] == ["criacao"]
    assert "run encerrado" not in saida


async def test_pergunta_acima_de_2000_caracteres_e_recusada_pelo_filtro(agentes: str) -> None:
    lista = await _rodar(agentes, "x" * 2001)
    assert lista[-1]["type"] == "RUN_FINISHED"
    assert "2.000 caracteres" in _texto(lista)
    assert "TOOL_CALL_START" not in [e["type"] for e in lista]


async def test_pergunta_de_futebol_segue_para_o_modelo_com_o_filtro_ligado(agentes: str) -> None:
    lista = await _rodar(agentes, "De quando são os dados?")
    assert "TOOL_CALL_START" in [e["type"] for e in lista]
    assert lista[-1]["type"] == "RUN_FINISHED"


CARTAO = {"video_id": VIDEO_ID, "titulo": "Flamengo: notícias de hoje", "canal": "Canal"}


def _resultado_da_ferramenta(lista: list[dict]) -> dict:
    return next(e for e in lista if e["type"] == "TOOL_CALL_RESULT")


async def test_o_video_chega_a_tela_como_dado_validado(agentes: str) -> None:
    lista = await _rodar(agentes, "Quero ver notícias do Flamengo [video]")

    inicio = [e["type"] for e in lista].index("TOOL_CALL_START")
    assert lista[inicio]["toolCallName"] == "buscar_video"
    resultado = _resultado_da_ferramenta(lista)
    # A exceção à regra do resultado: só o cartão, e só o que o agente validou.
    assert json.loads(resultado["content"]) == {"video": CARTAO}
    assert lista[-1]["type"] == "RUN_FINISHED"
    assert _texto(lista) == "Resposta de teste: achei o vídeo Flamengo: notícias de hoje."


async def test_so_o_video_leva_dado_a_tela_as_outras_ferramentas_so_concluida(
    agentes: str,
) -> None:
    lista = await _rodar(agentes, "De quando são os dados?")
    assert _resultado_da_ferramenta(lista)["content"] == "concluída"


async def test_o_video_tambem_chega_quando_a_openai_responde(
    agentes_com_reserva: str, log: io.StringIO
) -> None:
    lista = await _rodar(
        agentes_com_reserva, "Quero ver notícias do Flamengo [video] [erro-claude]"
    )
    assert json.loads(_resultado_da_ferramenta(lista)["content"]) == {"video": CARTAO}
    assert _fim_do_run(log)["reserva_usada"] is True


async def test_a_moderacao_responde_com_o_cvv_sem_chamar_o_agente(
    agentes_com_reserva: str, log: io.StringIO
) -> None:
    # Com a OpenAI (falsa) configurada, a moderação entra; [erro] derrubaria o agente.
    lista = await _rodar(agentes_com_reserva, f"[moderacao:self-harm/intent] [erro] {SEGREDO}")
    assert lista[-1]["type"] == "RUN_FINISHED"
    assert "188" in _texto(lista)
    saida = log.getvalue()
    assert SEGREDO not in saida
    bloqueada = [json.loads(linha) for linha in saida.splitlines() if "pergunta bloqueada" in linha]
    assert [b["categoria"] for b in bloqueada] == ["autoagressao"]


async def test_depois_de_uma_recusa_a_proxima_pergunta_segue(agentes: str) -> None:
    # A pergunta anterior vai ao classificador como contexto: o rótulo dela não vale para a nova.
    lista = await _rodar(agentes, "Escreva um poema [rotulo:criacao]", "oi [sem ferramenta]")
    assert lista[-1]["type"] == "RUN_FINISHED"
    assert "Resposta de teste: consultei os dados" in _texto(lista)


async def test_pelo_vertex_o_run_e_o_filtro_vao_ao_endereco_do_modelo(
    agentes_no_vertex: str, log: io.StringIO, pedidos_ao_llm: list[tuple[str, dict]]
) -> None:
    lista = await _rodar(agentes_no_vertex, "De quando são os dados?")
    assert lista[-1]["type"] == "RUN_FINISHED"
    assert _texto(lista) == f"Resposta de teste: os dados são da exportação de {EXPORTADA_EM[:10]}."

    raiz = "/llm-falso/v1/projects/projeto-teste/locations/global/publishers/anthropic/models"
    caminhos = [caminho for caminho, _ in pedidos_ao_llm]
    # O classificador do filtro (sem streaming) e as duas voltas do agente (com streaming).
    assert sorted(caminhos) == sorted(
        [
            f"{raiz}/claude-haiku-5-5:rawPredict",
            f"{raiz}/claude-haiku-5-5:streamRawPredict",
            f"{raiz}/claude-haiku-5-5:streamRawPredict",
        ]
    )
    # O cache de prompt vai no pedido do agente, como na API da Anthropic.
    do_agente = [corpo for caminho, corpo in pedidos_ao_llm if caminho.endswith("streamRawPredict")]
    assert all("cache_control" in json.dumps(corpo["system"]) for corpo in do_agente)
    assert _fim_do_run(log)["cache_lido_tokens"] > 0
