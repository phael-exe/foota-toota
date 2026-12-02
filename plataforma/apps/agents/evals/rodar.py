"""As perguntas de referência do chat nos modelos em teste: acerto, tempo, tokens, cache e custo.

Gasta crédito de verdade (centavos): só roda com a ANTHROPIC_API_KEY ou pelo Vertex AI
(AGENTS_LLM_PROVEDOR=vertex, ADR 0019), contra o MCP no ar (AGENTS_MCP_URL) lendo a API com a
amostra. O custo do relatório usa o preço da API da Anthropic (o do Vertex AI é o da tabela do
GCP). Uso, de dentro de apps/agents:

    pnpm eval [--modelos claude-haiku-5-5 claude-sonnet-5-5] [--casos lider_epl apelido]
"""

import argparse
import asyncio
import os
import re
import time
import tomllib
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog
from ag_ui.core import (
    RunAgentInput,
    RunErrorEvent,
    TextMessageContentEvent,
    ToolCallStartEvent,
    UserMessage,
)
from structlog.testing import capture_logs

from soccer_hub_agents.agent.fabrica import criar_fabrica
from soccer_hub_agents.contrato import Contexto, TimeDoUsuario, Usuario
from soccer_hub_agents.settings import parse_settings

PERGUNTAS = Path(__file__).with_name("perguntas.toml")
MODELOS = ["claude-haiku-5-5", "claude-sonnet-5-5"]
# US$ por milhão de tokens: entrada, saída, leitura e escrita (5 min) de cache.
PRECOS = {
    "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125),
    "claude-sonnet-5-5": (2.00, 10.00, 0.10, 2.50),
}


@dataclass
class Resultado:
    caso: str
    passou: bool
    motivos: list[str]
    segundos: float
    ferramentas: list[str]
    uso: dict[str, int] = field(default_factory=dict)
    custo: float = 0.0
    resposta: str = ""


def _tem(texto: str, alternativas: str) -> bool:
    return any(a.lower() in texto.lower() for a in alternativas.split("|"))


def _avaliar(caso: dict[str, Any], resposta: str, ferramentas: list[str], erro: str | None):
    motivos = [f"erro: {erro}"] if erro else []
    motivos += [
        f"não chamou {f}" for f in caso.get("ferramentas", []) if not _tem(" ".join(ferramentas), f)
    ]
    motivos += [f"faltou {c!r}" for c in caso.get("contem", []) if not _tem(resposta, c)]
    motivos += [f"não devia ter {n!r}" for n in caso.get("nao_contem", []) if _tem(resposta, n)]
    return motivos


def _custo(modelo: str, uso: dict[str, int]) -> float:
    entrada, saida, leitura, escrita = PRECOS[modelo]
    lidos, criados = uso["cache_lido_tokens"], uso["cache_criado_tokens"]
    # O input_tokens do LangChain já soma o que veio do cache e o que foi escrito nele.
    sem_cache = uso["input_tokens"] - lidos - criados
    total = sem_cache * entrada + uso["output_tokens"] * saida + lidos * leitura + criados * escrita
    return total / 1_000_000


async def _rodar(fabrica: Any, modelo: str, caso: dict[str, Any], agora: datetime) -> Resultado:
    entrada = RunAgentInput(
        thread_id=str(uuid.uuid4()),
        run_id="eval",
        state=None,
        messages=[UserMessage(id="u1", content=caso["pergunta"])],
        tools=[],
        context=[],
        forwarded_props=None,
    )
    time_do_coracao = caso.get("time_do_coracao")
    contexto = Contexto(
        usuario=Usuario(
            nome="Wagner",
            time_do_coracao=TimeDoUsuario(nome_curto=time_do_coracao) if time_do_coracao else None,
        ),
        agora=agora,
    )
    executor = await fabrica()
    ferramentas: list[str] = []
    partes: list[str] = []
    erro = None
    inicio = time.monotonic()
    with capture_logs() as logs:
        async for evento in executor(entrada, contexto):
            if isinstance(evento, ToolCallStartEvent):
                ferramentas.append(evento.tool_call_name)
            elif isinstance(evento, TextMessageContentEvent):
                partes.append(evento.delta)
            elif isinstance(evento, RunErrorEvent):
                erro = evento.code
    segundos = time.monotonic() - inicio
    fim = next(log for log in reversed(logs) if log["event"] == "run encerrado")
    chaves = ["input_tokens", "output_tokens", "cache_lido_tokens", "cache_criado_tokens"]
    uso = {k: fim[k] for k in chaves}
    resposta = "".join(partes)
    motivos = _avaliar(caso, resposta, ferramentas, erro)
    return Resultado(
        caso["id"], not motivos, motivos, segundos, ferramentas, uso, _custo(modelo, uso), resposta
    )


def _relatorio(modelo: str, resultados: list[Resultado]) -> str:
    acertos = sum(r.passou for r in resultados)
    tempos = sorted(r.segundos for r in resultados)
    entrada = sum(r.uso["input_tokens"] for r in resultados)
    lidos = sum(r.uso["cache_lido_tokens"] for r in resultados)
    custo = sum(r.custo for r in resultados)
    linhas = [
        f"## {modelo}",
        "",
        f"- Acerto: {acertos}/{len(resultados)}",
        f"- Tempo: mediana {tempos[len(tempos) // 2]:.1f} s, pior {tempos[-1]:.1f} s",
        f"- Tokens de entrada: {entrada}, dos quais {lidos} do cache ({lidos / entrada:.0%})",
        f"- Custo: US$ {custo:.4f} no total, US$ {custo / len(resultados):.5f} por pergunta",
        "",
        "| Caso | Passou | Tempo | Ferramentas | Custo (US$) | Motivo |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    linhas += [
        f"| {r.caso} | {'sim' if r.passou else 'não'} | {r.segundos:.1f} s | "
        f"{', '.join(r.ferramentas) or '-'} | {r.custo:.5f} | {'; '.join(r.motivos) or '-'} |"
        for r in resultados
    ]
    return "\n".join(linhas)


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modelos", nargs="+", default=MODELOS, choices=MODELOS)
    parser.add_argument("--casos", nargs="*", help="só estes ids")
    parser.add_argument("--respostas", action="store_true", help="imprime cada resposta")
    args = parser.parse_args()

    base = tomllib.loads(PERGUNTAS.read_text(encoding="utf-8"))
    casos = [c for c in base["caso"] if not args.casos or c["id"] in args.casos]
    agora = datetime.fromisoformat(base["agora"])
    # Sem o log no terminal: o relatório é a saída. O capture_logs pega o "run encerrado".
    structlog.configure(processors=[structlog.processors.KeyValueRenderer()])
    for modelo in args.modelos:
        # Sem a reserva: se o Claude falhar, o caso falha, em vez de a OpenAI responder por ele.
        ambiente = {
            **os.environ,
            "AGENTS_MODEL": modelo,
            "AGENTS_LLM_URL": "",
            "OPENAI_API_KEY": "",
            "AGENTS_FALLBACK_LLM_URL": "",
        }
        fabrica = criar_fabrica(parse_settings(ambiente))
        resultados = [await _rodar(fabrica, modelo, caso, agora) for caso in casos]
        print(_relatorio(modelo, resultados), end="\n\n")
        if args.respostas:
            for r in resultados:
                print(f"### {r.caso}\n\n{re.sub(r'\n+', ' ', r.resposta)}\n")


if __name__ == "__main__":
    asyncio.run(main())
