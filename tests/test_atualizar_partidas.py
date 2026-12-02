"""A coleta do batch (o Python embutido em scripts/atualizar_partidas.sh).

O trecho roda só dentro do Cloud Run Job, então um nome renomeado nos scripts
só aparecia na execução das 09:00. Aqui o trecho é lido do .sh e cada nome que
ele usa dos módulos de scripts/ precisa existir neles, sem importar nada (as
coletas fazem rede).
"""

from __future__ import annotations

import ast
import re
from pathlib import Path


RAIZ = Path(__file__).resolve().parent.parent
SCRIPTS = RAIZ / "scripts"


def _trecho_python() -> ast.Module:
    sh = (SCRIPTS / "atualizar_partidas.sh").read_text(encoding="utf-8")
    trecho = re.search(r"<<'EOF'\n(.*?)\nEOF\n", sh, re.S)
    assert trecho, "o heredoc da coleta sumiu de atualizar_partidas.sh"
    return ast.parse(trecho.group(1))


def _nomes_do_modulo(modulo: str) -> set[str]:
    arvore = ast.parse((SCRIPTS / f"{modulo}.py").read_text(encoding="utf-8"))
    nomes = set()
    for no in arvore.body:
        if isinstance(no, ast.FunctionDef | ast.ClassDef):
            nomes.add(no.name)
        elif isinstance(no, ast.Assign):
            nomes |= {a.id for a in no.targets if isinstance(a, ast.Name)}
        elif isinstance(no, ast.ImportFrom | ast.Import):
            nomes |= {a.asname or a.name for a in no.names}
    return nomes


def test_a_coleta_do_batch_so_usa_nomes_que_existem_nos_scripts():
    trecho = _trecho_python()
    apelidos: dict[str, str] = {}
    usados: list[tuple[str, str]] = []
    for no in ast.walk(trecho):
        if isinstance(no, ast.Import):
            for a in no.names:
                if (SCRIPTS / f"{a.name}.py").exists():
                    apelidos[a.asname or a.name] = a.name
        elif (
            isinstance(no, ast.ImportFrom)
            and no.module
            and (SCRIPTS / f"{no.module}.py").exists()
        ):
            usados += [(no.module, a.name) for a in no.names]
    for no in ast.walk(trecho):
        if (
            isinstance(no, ast.Attribute)
            and isinstance(no.value, ast.Name)
            and no.value.id in apelidos
        ):
            usados.append((apelidos[no.value.id], no.attr))

    # O teste não passa vazio: a coleta usa ao menos o fetch_bronze
    assert "fetch_bronze" in {m for m, _ in usados}
    faltando = [
        f"{modulo}.{nome}"
        for modulo, nome in usados
        if nome not in _nomes_do_modulo(modulo)
    ]
    assert faltando == []
