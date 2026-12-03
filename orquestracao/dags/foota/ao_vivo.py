"""O estado ao vivo dos jogos para a plataforma, sem esperar o batch diário.

A plataforma lê só o bucket público, e o batch exporta uma vez por dia: o que o
streaming sabe (placar parcial, jogo encerrado) não chegava à tela até o dia
seguinte. A cada execução da coleta ao vivo, a view `gold.partidas_ao_vivo` vira
o `ao_vivo/partidas.json` do bucket, que a plataforma relê a cada minuto e põe
por cima do `silver/matches` da última exportação. O manifesto não muda: um
placar novo não dispara a recarga inteira dos dados.

Funções puras; o upload fica no DAG (`coleta_ao_vivo`).
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from datetime import datetime
from typing import Any

from foota.config import PROJETO


ARQUIVO = "ao_vivo/partidas.json"
STATUS = frozenset(
    {"scheduled", "in_play", "finished", "postponed", "cancelled"}
)


def consulta(projeto: str = PROJETO) -> str:
    return (
        "SELECT match_id, league_id, status, score_home, score_away,"
        " atualizado_em"
        f" FROM `{projeto}.gold.partidas_ao_vivo`"
        " ORDER BY atualizado_em DESC"
    )


def _gols(valor: Any) -> int | None:
    return None if valor is None else int(valor)


def documento(linhas: Iterable[Mapping[str, Any]], agora: datetime) -> str:
    """O JSON do arquivo, com um jogo por linha da view. Um status fora do
    vocabulário da silver fica de fora: a plataforma não saberia mostrá-lo."""
    partidas = [
        {
            "match_id": linha["match_id"],
            "league_id": linha["league_id"],
            "status": linha["status"],
            "score_home": _gols(linha["score_home"]),
            "score_away": _gols(linha["score_away"]),
            "atualizado_em": linha["atualizado_em"].isoformat(),
        }
        for linha in linhas
        if linha["status"] in STATUS
    ]
    return json.dumps(
        {"gerado_em": agora.isoformat(), "partidas": partidas},
        ensure_ascii=False,
    )
