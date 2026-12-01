"""A rota do agente com um executor falso: o que ela recusa, o batimento e o teto do run."""

import asyncio
from collections.abc import AsyncGenerator
from typing import Any

import httpx2
import pytest
from ag_ui.core import BaseEvent, RunAgentInput, RunFinishedEvent, RunStartedEvent

from soccer_hub_agents import rotas
from soccer_hub_agents.contrato import Contexto, EntradaInvalida, Executor
from soccer_hub_agents.guardrails import sem_filtro
from soccer_hub_agents.main import create_app
from soccer_hub_agents.settings import Settings

from .conftest import TOKEN
from .corpo import corpo, eventos

pytestmark = pytest.mark.anyio

SETTINGS = Settings.model_validate(
    {
        "APP_ENV": "qa",
        "LOG_LEVEL": "warning",
        "AGENTS_MCP_URL": "http://mcp/mcp",
        "AGENTS_LLM_URL": "http://llm",
        "AGENTS_TOKEN_INTERNO": TOKEN,
    }
)
CABECALHOS = {"x-token-interno": TOKEN}


def _fabrica(executor: Executor) -> Any:
    async def fabricar() -> Executor:
        return executor

    return fabricar


async def _rapido(entrada: RunAgentInput, contexto: Contexto) -> AsyncGenerator[BaseEvent]:
    yield RunStartedEvent(thread_id=entrada.thread_id, run_id=entrada.run_id)
    yield RunFinishedEvent(thread_id=entrada.thread_id, run_id=entrada.run_id)


async def _post(fabrica: Any, **kwargs: Any) -> httpx2.Response:
    # Só as regras: estes testes são da rota, não dos modelos do filtro.
    app = create_app(SETTINGS, fabrica=fabrica, filtro=sem_filtro)
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app), base_url="http://agentes"
    ) as http:
        return await http.post("/agentes/futebol", **kwargs)


async def test_um_run_valido_responde_em_sse() -> None:
    resposta = await _post(_fabrica(_rapido), json=corpo("oi"), headers=CABECALHOS)
    assert resposta.status_code == 200
    assert resposta.headers["content-type"].startswith("text/event-stream")
    assert [e["type"] for e in eventos(resposta.text)] == ["RUN_STARTED", "RUN_FINISHED"]


async def test_so_aceita_json() -> None:
    resposta = await _post(_fabrica(_rapido), content=b"oi", headers=CABECALHOS)
    assert (resposta.status_code, resposta.json()) == (415, {"error": "so_json"})


@pytest.mark.parametrize("cabecalhos", [{}, {"x-token-interno": "outro"}])
async def test_sem_o_token_interno_e_401(cabecalhos: dict[str, str]) -> None:
    resposta = await _post(_fabrica(_rapido), json=corpo("oi"), headers=cabecalhos)
    assert resposta.status_code == 401


@pytest.mark.parametrize(
    "mudanca",
    [
        {"threadId": "não-é-uuid"},
        {"runId": "tem espaço"},
        {"messages": "não é lista"},
        {"forwardedProps": {"usuario": {"nome": 3}}},
    ],
)
async def test_entrada_fora_do_formato_e_400(mudanca: dict[str, Any]) -> None:
    resposta = await _post(_fabrica(_rapido), json=corpo("oi") | mudanca, headers=CABECALHOS)
    assert (resposta.status_code, resposta.json()) == (400, {"error": "entrada_invalida"})


async def test_conversa_sem_pergunta_e_400() -> None:
    async def sem_pergunta(entrada: RunAgentInput, contexto: Contexto) -> AsyncGenerator[BaseEvent]:
        raise EntradaInvalida("vazia")
        yield  # pragma: no cover

    resposta = await _post(_fabrica(sem_pergunta), json=corpo("oi"), headers=CABECALHOS)
    assert resposta.status_code == 400


async def test_mcp_fora_do_ar_e_503() -> None:
    async def fabricar() -> Executor:
        raise ConnectionError("mcp fora")

    resposta = await _post(fabricar, json=corpo("oi"), headers=CABECALHOS)
    assert (resposta.status_code, resposta.json()) == (503, {"error": "ferramentas_indisponiveis"})


async def test_batimento_e_teto_cancelam_o_run(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rotas, "BATIMENTO_SEGUNDOS", 0.05)
    monkeypatch.setattr(rotas, "TETO_DO_RUN_SEGUNDOS", 0.3)
    cancelado = asyncio.Event()

    async def travado(entrada: RunAgentInput, contexto: Contexto) -> AsyncGenerator[BaseEvent]:
        yield RunStartedEvent(thread_id=entrada.thread_id, run_id=entrada.run_id)
        try:
            await asyncio.sleep(60)
        except asyncio.CancelledError:
            cancelado.set()
            raise
        yield RunFinishedEvent(thread_id=entrada.thread_id, run_id=entrada.run_id)

    resposta = await _post(_fabrica(travado), json=corpo("oi"), headers=CABECALHOS)

    assert ": ping" in resposta.text
    fim = eventos(resposta.text)[-1]
    assert (fim["type"], fim["code"]) == ("RUN_ERROR", "tempo_esgotado")
    assert cancelado.is_set()


async def test_executor_que_quebra_no_meio_ainda_fecha_com_run_error() -> None:
    async def quebra(entrada: RunAgentInput, contexto: Contexto) -> AsyncGenerator[BaseEvent]:
        yield RunStartedEvent(thread_id=entrada.thread_id, run_id=entrada.run_id)
        raise RuntimeError("inesperado")

    resposta = await _post(_fabrica(quebra), json=corpo("oi"), headers=CABECALHOS)
    fim = eventos(resposta.text)[-1]
    assert (fim["type"], fim["code"]) == ("RUN_ERROR", "erro_do_agente")
