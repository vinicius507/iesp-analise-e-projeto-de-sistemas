from datetime import timedelta
from typing import NamedTuple
from urllib.parse import parse_qs, urlsplit

import pytest
from sqlalchemy import text

from aegir_hotel.core.emails import EmailService

RESERVAS_ROUTE = "/api/reservas"


class Email(NamedTuple):
    to: str
    subject: str
    body: str


@pytest.fixture(autouse=True)
def emails(client):
    """Capture the e-mails; autouse, so no test of the module reaches SMTP."""

    captured = []

    class CapturingEmailService:
        def send(self, *, to, subject, body):
            captured.append(Email(to, subject, body))

    client.app.dependency_overrides[EmailService] = CapturingEmailService
    return captured


@pytest.fixture
def solicitacao(hoje):
    """The body of a reserva of the tipo-teste, `inicio` days from today."""

    def build(*, inicio=10, noites=2):
        check_in = hoje + timedelta(days=inicio)
        return {
            "codigo": "tipo-teste",
            "data_check_in": check_in.isoformat(),
            "data_check_out": (check_in + timedelta(days=noites)).isoformat(),
            "quantidade_hospedes": 2,
        }

    return build


@pytest.fixture
def reservar(client, solicitacao):
    """Create a pending reserva of the cliente of the session."""

    def create(*, inicio=10, noites=2):
        body = solicitacao(inicio=inicio, noites=noites)
        response = client.post(RESERVAS_ROUTE, json=body)
        assert response.status_code == 201
        return response.json()

    return create


@pytest.fixture
def gerar_pix(client):
    """Generate the PIX of a reserva and return its token."""

    def generate(reserva_id):
        response = client.post(f"{RESERVAS_ROUTE}/{reserva_id}/pix")
        assert response.status_code == 200
        return parse_qs(urlsplit(response.json()["link"]).query)["token"][0]

    return generate


@pytest.fixture
def pagar(client, gerar_pix):
    """Confirm the PIX of a reserva, which pays its cobrança."""

    def pay(reserva_id):
        token = gerar_pix(reserva_id)
        response = client.post("/api/pagamentos/pix/confirmar", json={"token": token})
        assert response.status_code == 200

    return pay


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
def read_sql(database):
    def read(statement, **params):
        rows = database.execute(text(statement), params).all()
        database.commit()
        return [tuple(row) for row in rows]

    return read


@pytest.fixture
def status_reserva(read_sql):
    def read(reserva_id):
        [(status,)] = read_sql(
            "SELECT status::text FROM reservas WHERE id = :id", id=reserva_id
        )
        return status

    return read


@pytest.fixture
def cobranca(read_sql):
    """The status of the cobrança of a reserva and of each PIX, or None."""

    def read(reserva_id):
        rows = read_sql(
            "SELECT c.status::text,"
            " array_remove(array_agg(p.status::text ORDER BY p.criado_em), NULL)"
            " FROM cobrancas c LEFT JOIN pagamentos_pix p ON p.cobranca_id = c.id"
            " WHERE c.reserva_id = :id GROUP BY c.id",
            id=reserva_id,
        )
        if not rows:
            return None
        [(status, pix)] = rows
        return {"status": status, "pix": list(pix)}

    return read


@pytest.fixture
def eventos_auditoria(read_sql):
    def read(reserva_id):
        return read_sql(
            "SELECT r.acao::text, e.ator_usuario_id FROM eventos_auditoria_reserva r"
            " JOIN eventos_auditoria e ON e.id = r.evento_auditoria_id"
            " WHERE r.reserva_id = :id ORDER BY e.id",
            id=reserva_id,
        )

    return read
