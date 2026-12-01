from pathlib import Path

import pytest

from soccer_hub_api.settings import (
    InvalidSettingsError,
    Settings,
    parse_database_url,
    parse_settings,
)

ENV_DIR = Path(__file__).resolve().parents[3] / "env"

base = {
    "DATABASE_URL": "postgresql+psycopg://u:p@localhost:5432/soccer_hub",
    "APP_URL": "http://localhost:3000",
    "AUTH_SECRET": "x" * 32,
    "GOOGLE_CLIENT_ID": "id-de-teste.apps.googleusercontent.com",
    "GOOGLE_CLIENT_SECRET": "segredo-de-teste",
}

# Os vazios dos env/*.env são injetados (deploy) ou vêm do .env pessoal (local); no teste, exemplos.
INJECTED = {
    "DATABASE_URL": "postgresql+psycopg://u:p@db.interno:5432/soccer_hub",
    "APP_URL": "https://soccerhub.example",
    "AUTH_SECRET": "y" * 32,
    "GOOGLE_CLIENT_ID": "id.apps.googleusercontent.com",
    "GOOGLE_CLIENT_SECRET": "segredo",
}


def issues_of(source: dict[str, str]) -> list[str]:
    with pytest.raises(InvalidSettingsError) as excinfo:
        parse_settings(source)
    return excinfo.value.issues


def fields_of(issues: list[str]) -> list[str]:
    return sorted(issue.split(":")[0] for issue in issues)


def read_env_file(path: Path) -> dict[str, str]:
    pairs = (
        line.split("=", 1)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    )
    return {key.strip(): value.strip() for key, value in pairs}


def test_applies_the_defaults() -> None:
    settings = parse_settings(base)
    assert settings.APP_ENV == "local"
    assert settings.API_HOST == "127.0.0.1"
    assert settings.PORT == 8000
    assert settings.LOG_LEVEL == "info"


def test_lists_every_problem_at_once() -> None:
    issues = issues_of({"APP_ENV": "dev", "PORT": "abc", "LOG_LEVEL": "verbose"})
    assert fields_of(issues) == [
        "APP_ENV",
        "APP_URL",
        "AUTH_SECRET",
        "DATABASE_URL",
        "GOOGLE_CLIENT_ID",
        "GOOGLE_CLIENT_SECRET",
        "LOG_LEVEL",
        "PORT",
    ]


@pytest.mark.parametrize("value", ["", "   "])
def test_blank_counts_as_missing(value: str) -> None:
    assert issues_of({**base, "DATABASE_URL": value}) == ["DATABASE_URL: obrigatória"]


@pytest.mark.parametrize(
    "url",
    [
        "postgres://u:p@localhost/soccer_hub",
        "postgresql://u:p@localhost/soccer_hub",
        "postgresql+asyncpg://u:p@localhost/soccer_hub",
        "não é uma url",
    ],
)
def test_database_url_must_use_psycopg(url: str) -> None:
    # Com outro driver, a API subiria e só falharia na primeira consulta.
    [issue] = issues_of({**base, "DATABASE_URL": url})
    assert issue.startswith("DATABASE_URL:")


@pytest.mark.parametrize("port", ["0", "65536"])
def test_port_must_be_valid(port: str) -> None:
    assert fields_of(issues_of({**base, "PORT": port})) == ["PORT"]


@pytest.mark.parametrize("name", ["local", "qa", "prod"])
def test_versioned_env_files_are_valid(name: str) -> None:
    # Quebrar ou remover uma variável de um env/*.env derruba este teste antes de derrubar o deploy.
    source = read_env_file(ENV_DIR / f"{name}.env")
    source = {**source, **{key: value for key, value in INJECTED.items() if not source[key]}}
    assert parse_settings(source).APP_ENV == name


@pytest.mark.parametrize("name", ["local", "qa", "prod"])
def test_versioned_env_files_list_every_setting(name: str) -> None:
    # Sem isto, um default cobriria a remoção (API_HOST some do prod.env e a API escuta só em
    # 127.0.0.1) sem nenhum teste avisar.
    missing = set(Settings.model_fields) - set(read_env_file(ENV_DIR / f"{name}.env"))
    assert missing == set()


def test_database_password_stays_out_of_repr_and_issues() -> None:
    settings = parse_settings({**base, "DATABASE_URL": "postgresql+psycopg://u:senha-do-banco@h/d"})
    assert "senha-do-banco" not in repr(settings)
    issues = issues_of({**base, "DATABASE_URL": "postgresql://u:senha-do-banco@h/d"})
    assert "senha-do-banco" not in " ".join(issues)


@pytest.mark.parametrize("name", ["qa", "prod"])
def test_deployed_env_files_carry_no_database_credentials(name: str) -> None:
    # A URL do banco tem a senha: em QA e prod ela é sempre injetada, nunca versionada.
    assert read_env_file(ENV_DIR / f"{name}.env")["DATABASE_URL"] == ""


@pytest.mark.parametrize("name", ["local", "qa", "prod"])
def test_no_env_file_versions_the_google_secret(name: str) -> None:
    # O secret do cliente OAuth vive no .env pessoal (local) ou no Secret Manager (deploy).
    assert read_env_file(ENV_DIR / f"{name}.env")["GOOGLE_CLIENT_SECRET"] == ""


@pytest.mark.parametrize("name", ["qa", "prod"])
def test_deployed_env_files_inject_the_auth_secret(name: str) -> None:
    assert read_env_file(ENV_DIR / f"{name}.env")["AUTH_SECRET"] == ""


def test_secrets_stay_out_of_repr() -> None:
    settings = parse_settings(
        {**base, "AUTH_SECRET": "a" * 31 + "-assinatura", "GOOGLE_CLIENT_SECRET": "segredo-google"}
    )
    assert "assinatura" not in repr(settings)
    assert "segredo-google" not in repr(settings)


def test_auth_secret_needs_32_characters() -> None:
    assert fields_of(issues_of({**base, "AUTH_SECRET": "curto"})) == ["AUTH_SECRET"]


@pytest.mark.parametrize(
    "url", ["localhost:3000", "ftp://site", "http://localhost:3000/app", "http://h/?x=1"]
)
def test_app_url_is_only_an_origin(url: str) -> None:
    assert fields_of(issues_of({**base, "APP_URL": url})) == ["APP_URL"]


def test_app_url_drops_the_trailing_slash() -> None:
    assert parse_settings({**base, "APP_URL": "http://localhost:3000/"}).APP_URL == (
        "http://localhost:3000"
    )


@pytest.mark.parametrize("app_env", ["qa", "prod"])
def test_outside_local_the_login_is_always_google(app_env: str) -> None:
    # Um provedor falso fora de local deixaria qualquer um entrar como qualquer pessoa.
    source = {
        **base,
        "APP_ENV": app_env,
        "APP_URL": "https://soccerhub.example",
        "GOOGLE_DISCOVERY_URL": "http://127.0.0.1:9000/.well-known/openid-configuration",
    }
    assert fields_of(issues_of(source)) == ["GOOGLE_DISCOVERY_URL"]


@pytest.mark.parametrize("app_env", ["qa", "prod"])
def test_outside_local_the_site_is_https(app_env: str) -> None:
    assert fields_of(issues_of({**base, "APP_ENV": app_env})) == ["APP_URL"]


def test_cross_rules_are_listed_even_when_a_field_fails() -> None:
    issues = issues_of({**base, "APP_ENV": "prod", "PORT": "abc"})
    assert fields_of(issues) == ["APP_URL", "PORT"]


def test_migrations_only_need_the_database_url() -> None:
    url = "postgresql+psycopg://u:p@localhost:5432/soccer_hub"
    assert parse_database_url({"DATABASE_URL": url}) == url


@pytest.mark.parametrize("value", ["", "postgres://u:p@h/d"])
def test_migrations_refuse_a_bad_database_url(value: str) -> None:
    with pytest.raises(InvalidSettingsError) as excinfo:
        parse_database_url({"DATABASE_URL": value})
    assert excinfo.value.issues[0].startswith("DATABASE_URL:")


@pytest.mark.parametrize("hours", ["0", "2161"])
def test_session_ttl_has_limits(hours: str) -> None:
    assert fields_of(issues_of({**base, "SESSION_TTL_HOURS": hours})) == ["SESSION_TTL_HOURS"]


@pytest.mark.parametrize(
    ("url", "origin"),
    [
        ("https://SoccerHub.Example", "https://soccerhub.example"),
        ("https://soccerhub.example:443", "https://soccerhub.example"),
        ("http://localhost:80", "http://localhost"),
        ("http://localhost:3000", "http://localhost:3000"),
    ],
)
def test_app_url_matches_the_browser_origin(url: str, origin: str) -> None:
    # O logout compara com o header Origin, que o navegador manda em minúsculas e sem porta padrão.
    assert parse_settings({**base, "APP_URL": url}).APP_URL == origin


def test_the_dev_auth_secret_is_refused_outside_local() -> None:
    source = {
        **base,
        "APP_ENV": "prod",
        "APP_URL": "https://soccerhub.example",
        "AUTH_SECRET": read_env_file(ENV_DIR / "local.env")["AUTH_SECRET"],
    }
    assert fields_of(issues_of(source)) == ["AUTH_SECRET"]
