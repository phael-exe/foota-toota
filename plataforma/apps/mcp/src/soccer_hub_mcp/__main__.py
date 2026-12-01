"""Sobe o MCP: `python -m soccer_hub_mcp [--reload]`.

Configuração inválida derruba o processo com a lista de problemas, antes de abrir a porta.
"""

import argparse
import os
import sys
from pathlib import Path

import uvicorn
from starlette.applications import Starlette

from soccer_hub_logs import configure_logging
from soccer_hub_mcp.app import create_app
from soccer_hub_mcp.settings import InvalidSettingsError, parse_settings


def create_app_from_env() -> Starlette:
    """A fábrica que o uvicorn chama (também no --reload, em outro processo)."""
    return create_app(parse_settings(os.environ))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="soccer_hub_mcp", description="Sobe o servidor MCP.")
    parser.add_argument("--reload", action="store_true", help="reinicia ao editar o código")
    args = parser.parse_args(argv)
    try:
        settings = parse_settings(os.environ)
    except InvalidSettingsError as error:
        print(error, file=sys.stderr)
        sys.exit(1)
    configure_logging(settings.APP_ENV, settings.LOG_LEVEL)
    uvicorn.run(
        "soccer_hub_mcp.__main__:create_app_from_env",
        factory=True,
        host=settings.MCP_HOST,
        port=settings.MCP_PORT,
        reload=args.reload,
        reload_dirs=[str(Path(__file__).parent)] if args.reload else None,
        log_config=None,
        access_log=False,
    )


if __name__ == "__main__":
    main()
