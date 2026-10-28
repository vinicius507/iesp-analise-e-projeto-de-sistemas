import pytest
from testcontainers.community.postgres import PostgresContainer

from aegir_hotel.app import create_app
from aegir_hotel.core.config import get_settings
from aegir_hotel.core.database import create_engine, get_engine


@pytest.fixture(autouse=True)
def auth_environment(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-only-secret-with-at-least-32-characters")
    monkeypatch.setenv("AUTH_ORIGIN", "http://localhost:8000")
    monkeypatch.setenv("AUTH_ALLOW_LOCAL_HTTP", "true")


@pytest.fixture(autouse=True)
def process_state():
    # Settings and engine live in the process; no test sees another test's.
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield
    get_settings.cache_clear()
    get_engine.cache_clear()


@pytest.fixture
def make_app():
    """Build an app whose settings and engine come from the test, not the environment."""

    def make_app(settings, engine=None):
        # A single engine: the lifespan disposes the same one the requests use.
        engine = engine if engine is not None else create_engine(settings)
        app = create_app()
        app.dependency_overrides[get_settings] = lambda: settings
        app.dependency_overrides[get_engine] = lambda: engine
        return app

    return make_app


@pytest.fixture(scope="session")
def database_url():
    try:
        import docker

        docker.from_env().ping()
    except Exception as exc:
        pytest.fail(f"Integration tests require a running Docker: {exc}", pytrace=False)
    with PostgresContainer("postgres:18", driver="psycopg") as postgres:
        yield postgres.get_connection_url()
