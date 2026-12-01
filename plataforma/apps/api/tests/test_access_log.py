import json

import pytest

from soccer_hub_api.main import create_app

from .conftest import running, settings_for

pytestmark = pytest.mark.anyio


async def test_access_log_has_the_route_template_and_never_the_query(
    migrated_database: str, capsys: pytest.CaptureFixture[str]
) -> None:
    app = create_app(settings_for(migrated_database, APP_ENV="prod", LOG_LEVEL="info"))
    async with running(app) as http:
        await http.get("/api/health?token=segredo-na-query")
        await http.get("/api/inexistente")

    out = capsys.readouterr().out
    assert "segredo-na-query" not in out
    access = [line for line in map(json.loads, out.splitlines()) if line["event"] == "requisição"]
    assert [(line["route"], line["status"]) for line in access] == [
        ("/api/health", 200),
        ("sem rota", 404),
    ]
    assert all(line["method"] == "GET" and line["duration_ms"] >= 0 for line in access)
