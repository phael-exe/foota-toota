from typing import Literal

from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel

from soccer_hub_api.db import database_is_up
from soccer_hub_api.paths import API_PREFIX

router = APIRouter(prefix=API_PREFIX, tags=["health"])


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    database: Literal["ok", "unavailable"]


@router.get(
    "/health",
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": Health}},
)
async def get_health(request: Request, response: Response) -> Health:
    """A API está no ar e alcança o banco. 503 quando o banco não responde."""
    if await database_is_up(request.app.state.engine):
        return Health(status="ok", database="ok")
    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return Health(status="degraded", database="unavailable")
