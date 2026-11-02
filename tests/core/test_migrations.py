import subprocess
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, make_url, text

TABLES = Path("src/aegir_hotel/core/tables.py")


def alembic(*args):
    return subprocess.run(
        ["uv", "run", "--locked", "alembic", *args],
        check=True,
        capture_output=True,
        text=True,
    )


@pytest.fixture(scope="module")
def migrations_database(database_url):
    # Its own database: `downgrade base` must not affect the other tests.
    engine = create_engine(database_url, isolation_level="AUTOCOMMIT")
    try:
        with engine.connect() as connection:
            connection.execute(text("CREATE DATABASE migrations"))
    finally:
        engine.dispose()
    url = make_url(database_url).set(database="migrations")
    return url.render_as_string(hide_password=False)


@pytest.fixture
def migration_heads(migrations_database, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", migrations_database)
    engine = create_engine(migrations_database)

    def read():
        with engine.connect() as connection:
            return set(MigrationContext.configure(connection).get_current_heads())

    try:
        yield read
    finally:
        engine.dispose()


def test_migrations_upgrade_downgrade_and_upgrade_again(migration_heads):
    heads = set(ScriptDirectory.from_config(Config("alembic.ini")).get_heads())

    alembic("upgrade", "head")
    assert migration_heads() == heads
    alembic("downgrade", "base")
    assert migration_heads() == set()
    alembic("upgrade", "head")
    assert migration_heads() == heads


def test_offline_mode_renders_migration_sql(migrations_database, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", migrations_database)
    sql = alembic("upgrade", "head", "--sql").stdout
    assert "CREATE TABLE usuarios" in sql
    assert "uq_usuarios_email_normalizado" in sql


def test_generated_tables_match_migrated_schema(migration_heads, tmp_path):
    alembic("upgrade", "head")
    output = tmp_path / "tables.py"
    subprocess.run(
        [
            "uv",
            "run",
            "--locked",
            "python",
            "scripts/generate_tables.py",
            "--output",
            str(output),
        ],
        check=True,
    )
    assert output.read_bytes() == TABLES.read_bytes()
