from datetime import UTC, date, datetime

from aegir_hotel.modules.reservas.domain import prazo_cancelamento


def test_prazo_cancelamento_is_72_hours_before_14h_in_milos_in_winter():
    assert prazo_cancelamento(date(2027, 1, 15)) == datetime(
        2027, 1, 12, 12, tzinfo=UTC
    )


def test_prazo_cancelamento_follows_summer_time_in_milos():
    assert prazo_cancelamento(date(2027, 7, 15)) == datetime(
        2027, 7, 12, 11, tzinfo=UTC
    )
