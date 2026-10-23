import pytest
from testcontainers.community.postgres import PostgresContainer


@pytest.fixture(autouse=True)
def auth_environment(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "segredo-exclusivo-dos-testes-com-32-caracteres")
    monkeypatch.setenv("AUTH_ORIGIN", "http://localhost:8000")
    monkeypatch.setenv("AUTH_ALLOW_LOCAL_HTTP", "true")


@pytest.fixture(scope="session")
def database_url():
    try:
        import docker

        docker.from_env().ping()
    except Exception as exc:
        pytest.fail(
            f"Testes de integração exigem Docker disponível: {exc}", pytrace=False
        )
    with PostgresContainer("postgres:18", driver="psycopg") as postgres:
        yield postgres.get_connection_url()
