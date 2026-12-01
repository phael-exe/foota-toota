"""A entrada do modelo: a janela da conversa, o contexto e o prefixo do cache."""

import re
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from ag_ui.core import AssistantMessage, RunAgentInput, ToolMessage, UserMessage
from langchain_core.messages import AIMessage, HumanMessage

from soccer_hub_agents.agent.execucao import (
    JANELA_DE_MENSAGENS,
    TAMANHO_MAXIMO_DA_MENSAGEM,
    para_langchain,
)
from soccer_hub_agents.agent.prompt import SISTEMA
from soccer_hub_agents.contrato import EntradaInvalida

AGORA = datetime(2026, 11, 13, 21, 30, tzinfo=ZoneInfo("America/Sao_Paulo"))


def _entrada(*mensagens: object) -> RunAgentInput:
    return RunAgentInput(
        thread_id="t",
        run_id="r",
        state=None,
        messages=list(mensagens),  # pyright: ignore[reportArgumentType]
        tools=[],
        context=[],
        forwarded_props=None,
    )


def _usuario(i: int, texto: str) -> UserMessage:
    return UserMessage(id=f"u{i}", content=texto)


def test_o_contexto_vai_na_frente_da_ultima_pergunta() -> None:
    mensagens = para_langchain(
        _entrada(_usuario(1, "Quem lidera?")), nome="Ana", time="Galo", agora=AGORA
    )
    assert len(mensagens) == 1
    texto = str(mensagens[0].content)
    assert texto.startswith("<contexto>\nAgora (horário de Brasília): 13/11/2026 21:30.")
    assert "Quem pergunta: Ana." in texto
    assert "Galo" in texto
    assert texto.endswith("Quem lidera?")


def test_so_o_texto_das_ultimas_trocas_e_nada_das_ferramentas() -> None:
    historico = []
    for i in range(8):
        historico += [_usuario(i, f"pergunta {i}"), AssistantMessage(id=f"a{i}", content=f"r {i}")]
    historico.append(ToolMessage(id="f", tool_call_id="c", content="dado bruto da ferramenta"))
    historico.append(_usuario(99, "x" * (TAMANHO_MAXIMO_DA_MENSAGEM + 500)))

    mensagens = para_langchain(_entrada(*historico), nome=None, time=None, agora=AGORA)

    assert len(mensagens) <= JANELA_DE_MENSAGENS
    assert all(isinstance(m, HumanMessage | AIMessage) for m in mensagens)
    assert all("dado bruto" not in str(m.content) for m in mensagens)
    assert "pergunta 0" not in str([m.content for m in mensagens])
    ultima = str(mensagens[-1].content)
    assert ultima.endswith("\n" + "x" * TAMANHO_MAXIMO_DA_MENSAGEM)


@pytest.mark.parametrize(
    "mensagens",
    [
        [],
        [AssistantMessage(id="a", content="oi")],
        [UserMessage(id="u", content="   ")],
    ],
)
def test_sem_pergunta_no_fim_a_entrada_e_invalida(mensagens: list[object]) -> None:
    with pytest.raises(EntradaInvalida):
        para_langchain(_entrada(*mensagens), nome=None, time=None, agora=AGORA)


def test_o_prefixo_do_cache_nao_muda_entre_perguntas() -> None:
    # Hora, data ou nome no prompt de sistema invalidariam o cache a cada pergunta.
    assert not re.search(r"\d{1,2}[/:]\d{2}", SISTEMA)
    assert "{" not in SISTEMA
