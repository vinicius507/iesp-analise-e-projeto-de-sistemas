from datetime import UTC, datetime
from urllib.parse import parse_qs, urlsplit

import pytest
from sqlalchemy import text

from aegir_hotel.core.emails import EmailService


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
def gerar_pix(client):
    """Generate the PIX of a reserva and return its token."""

    def generate(reserva_id):
        response = client.post(f"/api/reservas/{reserva_id}/pix")
        assert response.status_code == 200
        return parse_qs(urlsplit(response.json()["link"]).query)["token"][0]

    return generate


@pytest.fixture
def pagar(client, gerar_pix):
    """Confirm the PIX of a reserva, which pays its cobrança; no e-mail reaches SMTP."""

    class SilentEmailService:
        def send(self, *, to, subject, body):
            pass

    client.app.dependency_overrides[EmailService] = SilentEmailService

    def pay(reserva_id):
        token = gerar_pix(reserva_id)
        response = client.post("/api/pagamentos/pix/confirmar", json={"token": token})
        assert response.status_code == 200

    return pay


@pytest.fixture
def cobranca(database):
    """The stored cobrança of a reserva, with the status of each PIX, or None."""

    def read(reserva_id):
        row = database.execute(
            text(
                "SELECT c.status, c.reembolsada_em IS NOT NULL,"
                " array_remove(array_agg(p.status::text ORDER BY p.criado_em), NULL)"
                " FROM cobrancas c LEFT JOIN pagamentos_pix p ON p.cobranca_id = c.id"
                " WHERE c.reserva_id = :id GROUP BY c.id"
            ),
            {"id": reserva_id},
        ).one_or_none()
        database.commit()
        if row is None:
            return None
        status, reembolsada, pix = row
        return {"status": status, "reembolsada": reembolsada, "pix": list(pix)}

    return read
