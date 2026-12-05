import os
import subprocess
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine as create_sync_engine
from sqlalchemy import insert, text
from testcontainers.community.postgres import PostgresContainer

from aegir_hotel.app import create_app
from aegir_hotel.core import tables
from aegir_hotel.core.config import Settings, get_settings
from aegir_hotel.core.database import create_engine, get_engine
from aegir_hotel.core.tables import Acomodacoes, TiposAcomodacao
from aegir_hotel.modules.reservas.domain import HOTEL_TIMEZONE

ORIGIN = "http://localhost:8000"
JWT_SECRET = "test-only-secret-with-at-least-32-characters"


def pytest_collection_modifyitems(items):
    """Mark as integration every test that needs the database, even indirectly."""
    for item in items:
        if "database_url" in getattr(item, "fixturenames", ()):
            item.add_marker(pytest.mark.integration)


@pytest.fixture(autouse=True)
def auth_environment(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", JWT_SECRET)
    monkeypatch.setenv("AUTH_ORIGIN", ORIGIN)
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

    def build(settings, engine=None):
        # A single engine: the lifespan disposes the same one the requests use.
        engine = engine if engine is not None else create_engine(settings)
        app = create_app()
        app.dependency_overrides[get_settings] = lambda: settings
        app.dependency_overrides[get_engine] = lambda: engine
        return app

    return build


@pytest.fixture(scope="session")
def database_url():
    try:
        import docker

        docker.from_env().ping()
    except Exception as exc:
        pytest.fail(f"Integration tests require a running Docker: {exc}", pytrace=False)
    with PostgresContainer("postgres:18", driver="psycopg") as postgres:
        url = postgres.get_connection_url()
        # A non-UTC default proves the engine, not the image, sets the timezone.
        engine = create_sync_engine(url)
        try:
            with engine.begin() as connection:
                connection.execute(
                    text(
                        f'ALTER DATABASE "{postgres.dbname}" '
                        "SET timezone TO 'America/Sao_Paulo'"
                    )
                )
        finally:
            engine.dispose()
        yield url


@pytest.fixture(scope="session")
def migrated_database(database_url):
    subprocess.run(
        ["uv", "run", "--locked", "alembic", "upgrade", "head"],
        env={
            **os.environ,
            "DATABASE_URL": database_url,
        },
        check=True,
    )
    return database_url


@pytest.fixture
def settings(migrated_database):
    return Settings(database_url=migrated_database, _env_file=None)


@pytest.fixture
def client(make_app, settings, migrated_database):
    # Before, not after: rows inserted by data migrations must not reach the exact
    # assertions of the first test of the session.
    names = ", ".join(table.name for table in tables.Base.metadata.sorted_tables)
    engine = create_sync_engine(migrated_database)
    try:
        with engine.begin() as connection:
            connection.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
    finally:
        engine.dispose()
    with TestClient(make_app(settings), base_url=ORIGIN) as client:
        yield client


@pytest.fixture
def hoje():
    return datetime.now(HOTEL_TIMEZONE).date()


@pytest.fixture
def database(client, migrated_database):
    """Write rows after `client` has truncated the tables."""
    engine = create_sync_engine(migrated_database)
    try:
        with engine.connect() as connection:
            yield connection
    finally:
        engine.dispose()


@pytest.fixture
def create_tipo(database):
    """Store a tipo de acomodação of the test, outside the catálogo inicial."""

    def create(*, codigo="tipo-teste", numeros=("T-101", "T-102"), capacidade=2):
        tipo_id = database.scalars(
            insert(TiposAcomodacao)
            .values(
                nome=f"Tipo {codigo}",
                codigo=codigo,
                descricao="Tipo de acomodação de teste.",
                capacidade=capacidade,
                diaria_catalogo=Decimal("1280.00"),
                foto_url="/photos/tipo-teste.webp",
            )
            .returning(TiposAcomodacao.id)
        ).one()
        if numeros:
            database.execute(
                insert(Acomodacoes),
                [{"numero": n, "tipo_acomodacao_id": tipo_id} for n in numeros],
            )
        database.commit()
        return tipo_id

    return create


@pytest.fixture
def numero_acomodacao(database):
    def read(reserva_id):
        numero = database.scalars(
            text(
                "SELECT a.numero FROM reservas r"
                " JOIN acomodacoes a ON a.id = r.acomodacao_id WHERE r.id = :id"
            ),
            {"id": reserva_id},
        ).one()
        database.commit()
        return numero

    return read


def autenticar(client, *, perfil="CLIENTE", database=None):
    cadastro = {
        "nome": "Ana Souza",
        "email": f"ana-{uuid4()}@example.com",
        "senha": "Senha-de-teste1",
    }
    usuario = client.post("/api/auth/register", json=cadastro).json()
    if perfil != "CLIENTE":
        database.execute(
            text("UPDATE usuarios SET perfil = :perfil WHERE id = :id"),
            {"perfil": perfil, "id": usuario["id"]},
        )
        database.commit()
    assert client.post("/api/auth/login", json=cadastro).status_code == 204
    return usuario


@pytest.fixture
def cliente(client):
    return autenticar(client)


@pytest.fixture
def outro_cliente(client):
    """Authenticate another cliente, whose session replaces the current one."""

    return lambda: autenticar(client)


@pytest.fixture
def alterar_status(database):
    """
    Write the status of a reserva directly in the database, as the sistema,
    with the check-in and check-out instants that the status requires.
    """

    def write(reserva_id, status):
        database.execute(text("SELECT set_config('app.ator', 'sistema', true)"))
        database.execute(
            text(
                "UPDATE reservas SET status = CAST(:status AS status_reserva),"
                " check_in_realizado_em = CASE WHEN CAST(:status AS status_reserva)"
                " IN ('CHECK_IN_REALIZADO', 'CHECK_OUT_REALIZADO') THEN now() END,"
                " check_out_realizado_em = CASE WHEN CAST(:status AS status_reserva)"
                " = 'CHECK_OUT_REALIZADO' THEN now() END"
                " WHERE id = :id"
            ),
            {"status": status, "id": reserva_id},
        )
        database.commit()

    return write


@pytest.fixture
def recepcionista(client, database):
    return autenticar(client, perfil="RECEPCIONISTA", database=database)
