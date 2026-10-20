import subprocess

import pytest
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine


@pytest.mark.integration
def test_real_migrations(database_url, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", database_url)
    subprocess.run(["uv", "run", "--locked", "alembic", "upgrade", "head"], check=True)
    scripts = ScriptDirectory.from_config(Config("alembic.ini"))
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            current = MigrationContext.configure(connection).get_current_heads()
            assert set(current) == set(scripts.get_heads())
        subprocess.run(["uv", "run", "--locked", "alembic", "check"], check=True)
    finally:
        engine.dispose()
