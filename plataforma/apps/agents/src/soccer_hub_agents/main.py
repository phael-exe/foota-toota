"""O app dos agentes: o /health, a rota do agente e, fora de prod, o LLM falso."""

from fastapi import FastAPI

from soccer_hub_agents.agent.fabrica import criar_fabrica
from soccer_hub_agents.agent.filtro import criar_filtro
from soccer_hub_agents.contrato import FabricaDeExecutor
from soccer_hub_agents.guardrails import Filtro
from soccer_hub_agents.llm_falso import criar_llm_falso
from soccer_hub_agents.rotas import criar_rota
from soccer_hub_agents.settings import Settings
from soccer_hub_logs import configure_logging


def create_app(
    settings: Settings,
    *,
    fabrica: FabricaDeExecutor | None = None,
    filtro: Filtro | None = None,
) -> FastAPI:
    """`fabrica` e `filtro` são para os testes trocarem os modelos e as ferramentas."""
    configure_logging(settings.APP_ENV, settings.LOG_LEVEL)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    if settings.APP_ENV != "prod":
        app.include_router(criar_llm_falso(), prefix="/llm-falso")
    rota = criar_rota(
        settings, fabrica or criar_fabrica(settings), filtro or criar_filtro(settings)
    )
    app.include_router(rota)
    return app
