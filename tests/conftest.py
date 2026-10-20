import pytest
from testcontainers.community.postgres import PostgresContainer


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
