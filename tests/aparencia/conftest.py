from uuid import uuid4

import pytest
from sqlalchemy import create_engine, insert

from aegir_hotel.core.tables import ImagensProntas


@pytest.fixture
def database(client, migrated_database):
    """Write rows after `client` has truncated the tables."""
    engine = create_engine(migrated_database)
    try:
        with engine.connect() as connection:
            yield connection
    finally:
        engine.dispose()


@pytest.fixture(autouse=True)
def imagens_prontas(database):
    """The truncate removed the data migration: store the imagens of the tests."""

    database.execute(
        insert(ImagensProntas),
        [
            {"tipo": "FOTO_PERFIL", "codigo": "serpent"},
            {"tipo": "FOTO_PERFIL", "codigo": "orion"},
            {"tipo": "CAPA", "codigo": "main-pool"},
        ],
    )
    database.commit()


def autenticar(client):
    cadastro = {
        "nome": "Ana Souza",
        "email": f"ana-{uuid4()}@example.com",
        "senha": "Senha-de-teste1",
    }
    usuario = client.post("/api/auth/register", json=cadastro).json()
    assert client.post("/api/auth/login", json=cadastro).status_code == 204
    return usuario


@pytest.fixture
def usuario(client):
    return autenticar(client)


@pytest.fixture
def outro_usuario(client):
    """Authenticate another usuário, whose session replaces the current one."""

    return lambda: autenticar(client)
