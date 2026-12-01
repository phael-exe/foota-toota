import pytest

from soccer_hub_api.__main__ import main
from soccer_hub_api.main import create_app

from .conftest import resolve_test_database_url, settings_for


def test_invalid_configuration_stops_before_the_server(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("PORT", "abc")
    with pytest.raises(SystemExit) as excinfo:
        main([])
    assert excinfo.value.code == 1
    stderr = capsys.readouterr().err
    assert "DATABASE_URL: obrigatória" in stderr
    assert "PORT:" in stderr


def test_operation_ids_are_the_function_names() -> None:
    # O cliente TypeScript gerado usa o operationId como nome da função.
    schema = create_app(settings_for("postgresql+psycopg://u@h/d_test")).openapi()
    assert schema["paths"]["/api/health"]["get"]["operationId"] == "get_health"


@pytest.mark.parametrize("name", ["soccer_hub", "soccer_hub_test_copy", ""])
def test_refuses_a_database_not_named_test(name: str) -> None:
    environ = {"DATABASE_URL_TEST": f"postgresql+psycopg://u:p@localhost:5432/{name}"}
    with pytest.raises(RuntimeError, match="_test"):
        resolve_test_database_url(environ)
