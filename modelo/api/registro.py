"""Logs da API no formato do Cloud Logging e quem fez cada pedido.

No Cloud Run, cada linha JSON do stdout vira um `jsonPayload`: `severity` e
`message` fazem o papel de sempre e os outros campos (liga, match_id,
prediction_id, versão do modelo...) ficam filtráveis no Logs Explorer e viram
métricas por liga e no painel (orquestracao/observabilidade.sh).
"""

from __future__ import annotations

import base64
import binascii
import json
import logging
import sys


CAMPO_TRACE = "logging.googleapis.com/trace"


class LogJson(logging.Formatter):
    """Uma linha JSON por registro, com os campos de `record.campos`."""

    def format(self, record: logging.LogRecord) -> str:
        mensagem = record.getMessage()
        if record.exc_info:
            mensagem = f"{mensagem}\n{self.formatException(record.exc_info)}"
        saida = {
            "severity": record.levelname,
            "message": mensagem,
            "logger": record.name,
            **getattr(record, "campos", {}),
        }
        return json.dumps(saida, ensure_ascii=False, default=str)


def solicitante(autorizacao: str | None) -> str | None:
    """O e-mail no token de quem chamou: a conta dos workers do Dataflow, a do
    Job do batch, uma pessoa. A API é privada, então o Cloud Run já validou o
    token antes de repassá-lo; aqui só se lê a carga. Ele chega como
    `bearer <cabeçalho>.<carga>.SIGNATURE_REMOVED_BY_GOOGLE`."""
    esquema, _, token = (autorizacao or "").partition(" ")
    if esquema.lower() != "bearer":
        return None
    partes = token.strip().split(".")
    if len(partes) != 3:
        return None
    carga = partes[1] + "=" * (-len(partes[1]) % 4)
    try:
        dados = json.loads(base64.urlsafe_b64decode(carga))
    except (binascii.Error, ValueError):
        return None
    email = dados.get("email") if isinstance(dados, dict) else None
    return email if isinstance(email, str) else None


def trace(cabecalho: str | None, projeto: str | None) -> dict[str, str]:
    """O campo que põe o log dentro da requisição no Logs Explorer, a partir
    do X-Cloud-Trace-Context que o Cloud Run manda (TRACE_ID/SPAN;o=1)."""
    trace_id = (cabecalho or "").split("/", 1)[0]
    if not trace_id or not projeto:
        return {}
    return {CAMPO_TRACE: f"projects/{projeto}/traces/{trace_id}"}


def saida_de_log(nuvem: bool) -> logging.Handler:
    """O stdout em JSON no Cloud Run (`nuvem`), em texto na máquina."""
    saida = logging.StreamHandler(sys.stdout)
    if nuvem:
        saida.setFormatter(LogJson())
    else:
        saida.setFormatter(
            logging.Formatter("%(levelname)s %(name)s: %(message)s")
        )
    return saida
