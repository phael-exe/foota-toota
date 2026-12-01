"""O corpo de um run como a API manda, e a leitura do SSE que volta."""

import json
import uuid
from typing import Any


def corpo(*perguntas: str, **contexto: Any) -> dict[str, Any]:
    return {
        "threadId": str(uuid.uuid4()),
        "runId": "run_1",
        "state": None,
        "messages": [
            {"id": f"m{i}", "role": "user", "content": p} for i, p in enumerate(perguntas)
        ],
        "tools": [],
        "context": [],
        "forwardedProps": contexto or None,
    }


def eventos(sse: str) -> list[dict[str, Any]]:
    return [json.loads(linha[6:]) for linha in sse.splitlines() if linha.startswith("data: ")]
