"""Ponto de entrada do serviço: `uvicorn api.main:app`."""

from __future__ import annotations

import logging
import os

from .registro import saida_de_log
from .rotas import criar_app


# O Cloud Run define K_SERVICE: lá, uma linha JSON por log (jsonPayload)
logging.basicConfig(
    level=logging.INFO,
    handlers=[saida_de_log(nuvem=bool(os.environ.get("K_SERVICE")))],
)
app = criar_app(aquecer=True)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
