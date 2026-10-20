import asyncio
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from aegir_hotel.app import create_app
from aegir_hotel.core.config import Settings
from aegir_hotel.core.database import get_session
from aegir_hotel.modules.health.errors import DatabaseUnavailableError
from aegir_hotel.modules.health.repository import HealthRepository
from aegir_hotel.modules.health.service import HealthService


def settings(url="postgresql+psycopg://user:secret@localhost/db"):
    return Settings(database_url=url, _env_file=None)


@pytest.mark.parametrize("available", [True, False])
def test_health_contract(available):
    session = AsyncMock()
    if not available:
        session.execute.side_effect = OperationalError(
            "SELECT 1", {}, Exception("secret")
        )

    async def override_session():
        yield session

    app = create_app(settings())
    app.dependency_overrides[get_session] = override_session
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == (200 if available else 503)
    assert response.json() == (
        {"status": "ok"}
        if available
        else {
            "status": "error",
            "message": "Não foi possível acessar o banco de dados.",
        }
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


@pytest.mark.parametrize("dependency", [HealthRepository, HealthService])
def test_class_dependency_override(dependency):
    from aegir_hotel.modules.health.schemas import HealthOk

    replacement = AsyncMock(spec=dependency)
    if dependency is HealthService:
        replacement.check_health.return_value = HealthOk()
    app = create_app(settings())
    app.dependency_overrides[dependency] = lambda: replacement
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
    method = (
        replacement.check_health
        if dependency is HealthService
        else replacement.check_database
    )
    method.assert_awaited_once()


@pytest.mark.integration
def test_health_with_postgres(database_url):
    with TestClient(create_app(settings(database_url))) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


@pytest.mark.integration
def test_health_without_database(database_url):
    from sqlalchemy.engine import make_url

    url = make_url(database_url).set(database="banco_inexistente")
    with TestClient(
        create_app(settings(url.render_as_string(hide_password=False)))
    ) as client:
        response = client.get("/health")
        assert response.status_code == 503
        assert "banco_inexistente" not in response.text
