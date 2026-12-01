"""Sobe os agentes: `python -m soccer_hub_agents [--reload]`.

Configuração inválida derruba o processo com a lista de problemas, antes de abrir a porta.
"""

import argparse
import os
import sys
from pathlib import Path

import uvicorn
from fastapi import FastAPI

from soccer_hub_agents.main import create_app
from soccer_hub_agents.settings import InvalidSettingsError, parse_settings
from soccer_hub_logs import configure_logging


def create_app_from_env() -> FastAPI:
    """A fábrica que o uvicorn chama (também no --reload, em outro processo)."""
    return create_app(parse_settings(os.environ))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="soccer_hub_agents", description="Sobe os agentes.")
    parser.add_argument("--reload", action="store_true", help="reinicia ao editar o código")
    args = parser.parse_args(argv)
    try:
        settings = parse_settings(os.environ)
    except InvalidSettingsError as error:
        print(error, file=sys.stderr)
        sys.exit(1)
    configure_logging(settings.APP_ENV, settings.LOG_LEVEL)
    uvicorn.run(
        "soccer_hub_agents.__main__:create_app_from_env",
        factory=True,
        host=settings.AGENTS_HOST,
        port=settings.AGENTS_PORT,
        reload=args.reload,
        reload_dirs=[str(Path(__file__).parent)] if args.reload else None,
        log_config=None,
        access_log=False,
    )


if __name__ == "__main__":
    main()
