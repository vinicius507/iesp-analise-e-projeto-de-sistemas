from datetime import UTC, datetime

import pytest
from sqlalchemy import text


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
