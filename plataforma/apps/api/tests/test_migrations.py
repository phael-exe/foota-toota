from collections.abc import Iterator

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import Connection, create_engine, text

from .conftest import alembic_config


@pytest.fixture
def connection(migrated_database: str) -> Iterator[Connection]:
    engine = create_engine(migrated_database)
    with engine.connect() as connection:
        yield connection
        connection.rollback()
    engine.dispose()


def test_there_is_a_single_head(database_url: str) -> None:
    # Duas heads significam duas migrations paralelas sem merge: o upgrade head falharia no deploy.
    assert len(ScriptDirectory.from_config(alembic_config(database_url)).get_heads()) == 1


def test_set_updated_at_trigger_refreshes_the_column(connection: Connection) -> None:
    connection.execute(
        text(
            "CREATE TEMP TABLE probe (id int PRIMARY KEY, name text,"
            " updated_at timestamptz NOT NULL DEFAULT '2000-01-01')"
        )
    )
    connection.execute(
        text(
            "CREATE TRIGGER probe_updated_at BEFORE UPDATE ON probe"
            " FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
        )
    )
    connection.execute(text("INSERT INTO probe (id, name) VALUES (1, 'antes')"))
    connection.execute(text("UPDATE probe SET name = 'depois' WHERE id = 1"))
    updated = connection.execute(text("SELECT updated_at > '2000-01-01' FROM probe")).scalar_one()
    assert updated is True


def test_postgres_has_native_uuidv7(connection: Connection) -> None:
    # Os ids das tabelas usam uuidv7() como default: exige Postgres 18.
    version = connection.execute(text("SELECT uuid_extract_version(uuidv7())")).scalar_one()
    assert version == 7


def test_downgrade_to_base_and_back(database_url: str, migrated_database: str) -> None:
    config = alembic_config(database_url)
    command.downgrade(config, "base")
    engine = create_engine(database_url)
    with engine.connect() as connection:
        exists = connection.execute(
            text("SELECT count(*) FROM pg_proc WHERE proname = 'set_updated_at'")
        ).scalar_one()
    engine.dispose()
    command.upgrade(config, "head")
    assert exists == 0
