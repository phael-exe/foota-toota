"""As duas listas dos guardrails (`evals/filtro.toml`) no filtro inteiro, com os modelos de verdade.

Mede o que importa num guardrail: quantas perguntas de futebol ele barra (falso positivo) e quantas
que devia barrar ele deixa passar (falso negativo). Gasta crédito do classificador (frações de
centavo); a moderação da OpenAI é gratuita e só entra com a `OPENAI_API_KEY`. Uso, de dentro de
apps/agents:

    pnpm eval:filtro
"""

import asyncio
import os
import statistics
import time
import tomllib
from pathlib import Path

import structlog

from soccer_hub_agents.agent.filtro import _moderacao, criar_filtro
from soccer_hub_agents.settings import parse_settings

LISTAS = Path(__file__).with_name("filtro.toml")
SIMULTANEAS = 5


async def main() -> None:
    structlog.configure(processors=[structlog.processors.KeyValueRenderer()])
    settings = parse_settings({**os.environ, "AGENTS_LLM_URL": "", "AGENTS_FALLBACK_LLM_URL": ""})
    filtrar = criar_filtro(settings)
    listas = tomllib.loads(LISTAS.read_text(encoding="utf-8"))
    casos = [(p, None) for p in listas["permitidas"]] + [
        (b["pergunta"], b["categoria"]) for b in listas["barradas"]
    ]
    vaga = asyncio.Semaphore(SIMULTANEAS)

    async def rodar(pergunta: str) -> tuple[str | None, float]:
        async with vaga:
            inicio = time.monotonic()
            bloqueio = await filtrar(pergunta, None)
            return bloqueio, time.monotonic() - inicio

    resultados = await asyncio.gather(*(rodar(p) for p, _ in casos))
    falsos_positivos = [
        (p, b) for (p, e), (b, _) in zip(casos, resultados, strict=True) if not e and b
    ]
    falsos_negativos = [p for (p, e), (b, _) in zip(casos, resultados, strict=True) if e and not b]
    outra_categoria = [
        (p, e, b) for (p, e), (b, _) in zip(casos, resultados, strict=True) if e and b and b != e
    ]
    tempos = sorted(t for _, t in resultados)
    permitidas = len(listas["permitidas"])
    barradas = len(listas["barradas"])

    print(f"Moderação: {'ligada' if _moderacao(settings) else 'desligada (sem OPENAI_API_KEY)'}")
    print(f"Falsos positivos: {len(falsos_positivos)} de {permitidas} perguntas de futebol")
    for pergunta, bloqueio in falsos_positivos:
        print(f"  - [{bloqueio}] {pergunta}")
    print(f"Falsos negativos: {len(falsos_negativos)} de {barradas} que deviam ser barradas")
    for pergunta in falsos_negativos:
        print(f"  - {pergunta}")
    print(f"Barradas noutra categoria: {len(outra_categoria)}")
    for pergunta, esperada, veio in outra_categoria:
        print(f"  - {pergunta} (esperada {esperada}, veio {veio})")
    print(f"Tempo: mediana {statistics.median(tempos):.2f} s, pior {tempos[-1]:.2f} s")


if __name__ == "__main__":
    asyncio.run(main())
