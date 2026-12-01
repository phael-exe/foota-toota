"""Janela de jogo: quando o streaming precisa estar ligado.

O Dataflow cobra enquanto roda; desligado, os eventos do coletor esperam na
assinatura (até 7 dias) e nada se perde. Ele fica ligado de uma hora antes de
um jogo das ligas com modelo até três horas depois do início, para o
placar e o resultado chegarem ao BigQuery em minutos e as predições dos
eventos novos saírem na hora.

Um job ligado à mão (dataflow_liga_desliga, na demo) não é desligado aqui:
quem ligou à mão desliga à mão.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime, timedelta
from pathlib import Path

from foota.config import PROJETO


ANTES = timedelta(hours=1)
DEPOIS = timedelta(hours=3)
# Rótulo do job do Dataflow que diz quem o ligou
ROTULO = "ligado_por"
SQL = Path(__file__).resolve().parent / "sql"


def aberta(inicios: Iterable[datetime], agora: datetime) -> bool:
    return any(inicio - ANTES <= agora <= inicio + DEPOIS for inicio in inicios)


def ligado_por(rotulos: Mapping[str, str]) -> str:
    """Quem ligou o job ativo. Sem o rótulo, conta como ligado à mão: na
    dúvida, a janela não derruba um job que não é dela."""
    return rotulos.get(ROTULO, "manual")


def acao(aberta: bool, ligado_por: str | None) -> str:
    """'ligar', 'desligar' ou 'nada'. `ligado_por` é None sem job ativo."""
    if aberta:
        return "nada" if ligado_por else "ligar"
    return "desligar" if ligado_por == "janela" else "nada"


def consulta_inicios() -> str:
    texto = (SQL / "inicios_dos_jogos.sql").read_text(encoding="utf-8")
    return texto.replace("PROJECT", PROJETO)
