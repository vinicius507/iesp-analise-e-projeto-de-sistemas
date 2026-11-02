import asyncio
from unittest.mock import AsyncMock

import pytest
from sqlalchemy.exc import OperationalError

from aegir_hotel.core.config import Settings
from aegir_hotel.modules.health.errors import DatabaseUnavailableError
from aegir_hotel.modules.health.repository import HealthRepository


def settings():
    return Settings(
        database_url="postgresql+psycopg://user:secret@localhost/db", _env_file=None
    )


async def test_health_timeout():
    async def slow_query(statement):
        await asyncio.sleep(10)

    session = AsyncMock()
    session.execute.side_effect = slow_query
    with pytest.raises(DatabaseUnavailableError) as exc:
        config = settings().model_copy(update={"health_timeout_seconds": 0.01})
        await HealthRepository(session, config).check_database()
    assert isinstance(exc.value.__cause__, TimeoutError)


@pytest.mark.parametrize(
    "error",
    [OperationalError("SELECT 1", {}, Exception("secret")), OSError("secret")],
)
async def test_repository_translates_database_errors(error):
    session = AsyncMock()
    session.execute.side_effect = error
    with pytest.raises(DatabaseUnavailableError) as exc:
        await HealthRepository(session, settings()).check_database()
    assert exc.value.__cause__ is error
    assert "secret" not in str(exc.value)
    session.commit.assert_not_called()
