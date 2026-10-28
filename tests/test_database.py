from contextlib import asynccontextmanager

import pytest
from sqlalchemy import text

from aegir_hotel.core.config import Settings
from aegir_hotel.core.database import create_engine, get_session


@pytest.mark.integration
@pytest.mark.parametrize("commit", [True, False])
async def test_async_session_persists_only_with_explicit_commit(database_url, commit):
    settings = Settings(database_url=database_url, _env_file=None)
    engine = create_engine(settings)
    session_context = asynccontextmanager(get_session)
    try:
        async with engine.begin() as connection:
            await connection.execute(
                text("CREATE TABLE session_probe (name varchar NOT NULL)")
            )
        async with session_context(engine) as session:
            await session.execute(text("INSERT INTO session_probe VALUES ('test')"))
            if commit:
                await session.commit()
            result = await session.scalars(text("SELECT name FROM session_probe"))
            assert result.all() == ["test"]

        async with session_context(engine) as session:
            result = await session.scalars(text("SELECT name FROM session_probe"))
            assert result.all() == (["test"] if commit else [])
    finally:
        async with engine.begin() as connection:
            await connection.execute(text("DROP TABLE IF EXISTS session_probe"))
        await engine.dispose()
