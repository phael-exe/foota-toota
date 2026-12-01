"""O que a tela do chat recebe de cada ferramenta (ADR 0014).

Regra: a tela só vê que a consulta terminou ("concluída") ou falhou ("falhou"); o dado consultado
fica com o agente. **A exceção é o vídeo**: o cartão precisa do ID, do título e do canal. Esses três
campos vêm do resultado da ferramenta (a API validou o vídeo no YouTube), nunca do texto do modelo,
e são conferidos aqui antes de seguir: um ID fora do padrão não chega ao iframe do navegador.
"""

import json
import re
from typing import Any

CONCLUIDA = "concluída"
FALHOU = "falhou"
# O padrão dos IDs do YouTube: 11 caracteres de letras, números, "-" e "_".
ID_DO_VIDEO = re.compile(r"[A-Za-z0-9_-]{11}")
TAMANHO_MAXIMO_DO_TITULO = 200
TAMANHO_MAXIMO_DO_CANAL = 100


def _texto_curto(valor: object, limite: int) -> str | None:
    if not isinstance(valor, str) or not valor.strip():
        return None
    return valor.strip()[:limite]


def _video(saida: object) -> dict[str, str] | None:
    """O vídeo da saída da ferramenta, só com os três campos e só se o ID for de verdade."""
    conteudo: Any = getattr(saida, "content", saida)
    if not isinstance(conteudo, str):
        return None
    try:
        bruto = json.loads(conteudo).get("video")
    except (ValueError, AttributeError):
        return None
    if not isinstance(bruto, dict):
        return None
    video_id = bruto.get("id")
    titulo = _texto_curto(bruto.get("titulo"), TAMANHO_MAXIMO_DO_TITULO)
    canal = _texto_curto(bruto.get("canal"), TAMANHO_MAXIMO_DO_CANAL)
    if not (isinstance(video_id, str) and ID_DO_VIDEO.fullmatch(video_id) and titulo and canal):
        return None
    return {"video_id": video_id, "titulo": titulo, "canal": canal}


def resultado_para_a_tela(ferramenta: str, saida: object) -> str:
    """O conteúdo do `TOOL_CALL_RESULT` que vai ao navegador."""
    if getattr(saida, "status", None) == "error":
        return FALHOU
    if ferramenta == "buscar_video" and (video := _video(saida)):
        return json.dumps({"video": video}, ensure_ascii=False)
    return CONCLUIDA
