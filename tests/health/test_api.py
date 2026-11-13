from fastapi.testclient import TestClient
from sqlalchemy import make_url

from aegir_hotel.core.config import Settings

UNAVAILABLE = {"detail": "Não foi possível acessar o banco de dados."}


def test_health_with_database(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_without_database(make_app, database_url):
    url = make_url(database_url).set(database="missing_database")
    settings = Settings(
        database_url=url.render_as_string(hide_password=False), _env_file=None
    )
    with TestClient(make_app(settings)) as client:
        response = client.get("/api/health")
    assert response.status_code == 503
    assert response.json() == UNAVAILABLE
    assert "missing_database" not in response.text


def test_health_timeout(make_app, settings):
    # model_copy skips validation: settings reject a timeout of zero.
    settings = settings.model_copy(update={"health_timeout_seconds": 0})
    with TestClient(make_app(settings)) as client:
        response = client.get("/api/health")
    assert response.status_code == 503
    assert response.json() == UNAVAILABLE
