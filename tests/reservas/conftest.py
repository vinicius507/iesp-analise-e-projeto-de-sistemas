from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, insert, text

from aegir_hotel.core.tables import Acomodacoes, TiposAcomodacao
from aegir_hotel.modules.reservas.domain import HOTEL_TIMEZONE


@pytest.fixture
def hoje():
    return datetime.now(HOTEL_TIMEZONE).date()


@pytest.fixture
def clock(monkeypatch):
    """Fix the instant that the reservas domain reads as now."""

    from aegir_hotel.modules.reservas import domain

    class Clock(datetime):
        instant = datetime.now(UTC).replace(microsecond=0)

        @classmethod
        def now(cls, tz=None):
            return cls.fromtimestamp(cls.instant.timestamp(), tz)

    monkeypatch.setattr(domain, "datetime", Clock)
    return Clock


@pytest.fixture
def database(client, migrated_database):
    """Write rows after `client` has truncated the tables."""
    engine = create_engine(migrated_database)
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
def alterar_datas(database):
    """Write the dates of a reserva directly, since the API refuses past check-ins."""

    def write(reserva_id, data_check_in, data_check_out):
        database.execute(
            text(
                "UPDATE reservas SET data_check_in = :check_in,"
                " data_check_out = :check_out WHERE id = :id"
            ),
            {"check_in": data_check_in, "check_out": data_check_out, "id": reserva_id},
        )
        database.commit()

    return write


@pytest.fixture
def recepcionista(client, database):
    return autenticar(client, perfil="RECEPCIONISTA", database=database)
