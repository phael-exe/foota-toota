"""Só a pasta `agent/` importa o LangChain, o LangGraph e os SDKs dos LLMs (TID251, ADR 0011)."""

import ast
from pathlib import Path

PACOTE = Path(__file__).resolve().parents[1] / "src" / "soccer_hub_agents"
RESTRITOS = (
    "langchain",
    "langchain_core",
    "langchain_anthropic",
    "langchain_openai",
    "langgraph",
    "anthropic",
    "openai",
)


def _importados(arquivo: Path) -> set[str]:
    nomes: set[str] = set()
    for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8"))):
        if isinstance(no, ast.Import):
            nomes |= {a.name.split(".")[0] for a in no.names}
        elif isinstance(no, ast.ImportFrom) and no.module:
            nomes.add(no.module.split(".")[0])
    return nomes


def test_so_a_pasta_agent_importa_o_langchain() -> None:
    fora = [p for p in PACOTE.rglob("*.py") if "agent" not in p.relative_to(PACOTE).parts[:-1]]
    assert fora, "a varredura não achou os módulos"
    vazamentos = {str(p.relative_to(PACOTE)): sorted(_importados(p) & set(RESTRITOS)) for p in fora}
    assert {k: v for k, v in vazamentos.items() if v} == {}
