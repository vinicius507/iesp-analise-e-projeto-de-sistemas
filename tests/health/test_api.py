from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from aegir_hotel.core.config import Settings
from aegir_hotel.core.database import get_session
from aegir_hotel.modules.health.repository import HealthRepository
from aegir_hotel.modules.health.service import HealthService


def settings(url="postgresql+psycopg://user:secret@localhost/db"):
    return Settings(database_url=url, _env_file=None)


@pytest.mark.parametrize("available", [True, False])
def test_health_contract(make_app, available):
    session = AsyncMock()
    if not available:
        session.execute.side_effect = OperationalError(
            "SELECT 1", {}, Exception("secret")
        )

    async def override_session():
        yield session

    app = make_app(settings())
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


@pytest.mark.parametrize("dependency", [HealthRepository, HealthService])
def test_class_dependency_override(make_app, dependency):
    from aegir_hotel.modules.health.schemas import HealthOk

    replacement = AsyncMock(spec=dependency)
    if dependency is HealthService:
        replacement.check_health.return_value = HealthOk()
    app = make_app(settings())
    app.dependency_overrides[dependency] = lambda: replacement
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
    method = (
        replacement.check_health
        if dependency is HealthService
        else replacement.check_database
    )
    method.assert_awaited_once()


def test_health_with_postgres(make_app, database_url):
    with TestClient(make_app(settings(database_url))) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


def test_health_without_database(make_app, database_url):
    from sqlalchemy.engine import make_url

    url = make_url(database_url).set(database="missing_database")
    with TestClient(
        make_app(settings(url.render_as_string(hide_password=False)))
    ) as client:
        response = client.get("/health")
        assert response.status_code == 503
        assert "missing_database" not in response.text
