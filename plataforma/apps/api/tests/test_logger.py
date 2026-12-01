import json
import logging

import pytest
import structlog

from soccer_hub_api.logger import REDACTED, configure_logging, redact_sensitive

from .conftest import settings_for


def redact(**fields: object) -> dict:
    return dict(redact_sensitive(None, "info", dict(fields)))


@pytest.mark.parametrize(
    "key",
    ["password", "api_key", "apiKey", "accessToken", "AUTH_SECRET", "OpenAIKey", "set-cookie"],
)
def test_sensitive_keys_are_redacted(key: str) -> None:
    assert redact(**{key: "valor-secreto"})[key] == REDACTED


@pytest.mark.parametrize("key", ["input_tokens", "session_id", "keyboard", "monkey", "user_id"])
def test_ordinary_keys_pass_through(key: str) -> None:
    # A comparação é por segmento do nome: "monkey" e "keyboard" não contêm o segmento "key".
    assert redact(**{key: 42})[key] == 42


def test_redaction_reaches_nested_values_without_touching_the_caller() -> None:
    headers = {"authorization": "Bearer abc", "accept": "json"}
    pairs = [(b"cookie", b"sessao=abc"), (b"host", b"api")]
    result = redact(headers=headers, raw=pairs)
    assert result["headers"] == {"authorization": REDACTED, "accept": "json"}
    assert result["raw"] == [(b"cookie", REDACTED), (b"host", b"api")]
    assert headers["authorization"] == "Bearer abc"


def test_outside_local_logs_are_json_without_secrets(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(settings_for("postgresql+psycopg://u@h/d", APP_ENV="prod", LOG_LEVEL="info"))
    structlog.get_logger("teste").info("evento", password="valor-secreto", user_id=7)
    logging.getLogger("uvicorn.error").info("vindo do uvicorn")

    logging.getLogger("uvicorn.access").info('"GET /api/health?token=da-query HTTP/1.1" 200')

    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert lines[0]["event"] == "evento"
    assert lines[0]["password"] == REDACTED
    assert lines[0]["user_id"] == 7
    assert lines[1]["event"] == "vindo do uvicorn"
    assert "valor-secreto" not in json.dumps(lines)
    assert "da-query" not in json.dumps(lines)


def test_json_logs_carry_the_cloud_logging_severity(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(settings_for("postgresql+psycopg://u@h/d", APP_ENV="prod", LOG_LEVEL="info"))
    structlog.get_logger("teste").error("falhou")
    logging.getLogger("uvicorn.error").warning("vindo do uvicorn")

    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [line["severity"] for line in lines] == ["ERROR", "WARNING"]
