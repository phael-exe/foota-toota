"""Sobe a API: `python -m soccer_hub_api [--reload]`.

Configuração inválida derruba o processo com a lista de problemas, antes de abrir a porta.
"""

import argparse
import os
import sys
from pathlib import Path

import uvicorn

from soccer_hub_api.logger import configure_logging
from soccer_hub_api.settings import InvalidSettingsError, parse_settings


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="soccer_hub_api", description="Sobe a API.")
    parser.add_argument(
        "--reload", action="store_true", help="reinicia ao editar o código (desenvolvimento)"
    )
    args = parser.parse_args(argv)

    try:
        settings = parse_settings(os.environ)
    except InvalidSettingsError as error:
        print(error, file=sys.stderr)
        sys.exit(1)

    # Também aqui, e não só no create_app: no --reload, o processo que vigia os arquivos loga antes.
    configure_logging(settings)
    uvicorn.run(
        "soccer_hub_api.main:create_app",
        factory=True,
        host=settings.API_HOST,
        port=settings.PORT,
        reload=args.reload,
        reload_dirs=[str(Path(__file__).parent)] if args.reload else None,
        # Os logs do uvicorn passam pelo nosso formatador (logger.py); o de acesso dele grava a
        # query string e o IP, e fica no lugar dele o AccessLogMiddleware.
        log_config=None,
        access_log=False,
    )


if __name__ == "__main__":
    main()
