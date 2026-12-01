"""Grava o OpenAPI da API sem subir o servidor nem tocar o banco.

Uso: `python scripts/export_openapi.py <arquivo>` (sem arquivo, escreve no stdout). O cliente
TypeScript é gerado a partir desta saída.
"""

import json
import sys
from pathlib import Path

from soccer_hub_api.main import create_app
from soccer_hub_api.settings import Settings

# O OpenAPI não depende da configuração; o banco nunca é aberto (o lifespan não roda).
_PLACEHOLDER = Settings.model_validate(
    {
        "DATABASE_URL": "postgresql+psycopg://openapi@localhost/openapi",
        "APP_URL": "http://localhost:3000",
        "AUTH_SECRET": "openapi-" + "x" * 32,
        "GOOGLE_CLIENT_ID": "openapi",
        "GOOGLE_CLIENT_SECRET": "openapi",
    }
)


def main(argv: list[str]) -> None:
    document = json.dumps(create_app(_PLACEHOLDER).openapi(), indent=2, ensure_ascii=False) + "\n"
    if len(argv) > 1:
        Path(argv[1]).write_text(document, encoding="utf-8")
    else:
        sys.stdout.write(document)


if __name__ == "__main__":
    main(sys.argv)
