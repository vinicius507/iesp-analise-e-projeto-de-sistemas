from unittest.mock import AsyncMock

import pytest

from aegir_hotel.modules.health.errors import DatabaseUnavailableError
from aegir_hotel.modules.health.repository import HealthRepository
from aegir_hotel.modules.health.service import HealthService


async def test_service_handles_domain_error():
    repository = AsyncMock(spec=HealthRepository)
    repository.check_database.side_effect = DatabaseUnavailableError("secret")
    result = await HealthService(repository).check_health()
    assert result.status == "error"
    assert "secret" not in result.message
    repository.check_database.assert_awaited_once_with()


async def test_service_does_not_hide_programming_errors():
    repository = AsyncMock(spec=HealthRepository)
    repository.check_database.side_effect = ValueError("bug")
    with pytest.raises(ValueError):
        await HealthService(repository).check_health()
