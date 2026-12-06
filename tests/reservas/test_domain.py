from datetime import UTC, date, datetime, timedelta, timezone
from uuid import uuid4

from aegir_hotel.modules.reservas.domain import (
    CheckInDisponivel,
    OccupiedPeriod,
    check_ins_disponiveis,
    prazo_cancelamento,
    prazo_expiracao,
)


def dia(n):
    """The date of the night n of the period, from 1."""

    return date(2027, 1, 9 + n)


def test_prazo_cancelamento_is_72_hours_before_15h_in_milos_in_winter():
    assert prazo_cancelamento(date(2027, 1, 15)) == datetime(
        2027, 1, 12, 13, tzinfo=UTC
    )


def test_prazo_cancelamento_follows_summer_time_in_milos():
    assert prazo_cancelamento(date(2027, 7, 15)) == datetime(
        2027, 7, 12, 12, tzinfo=UTC
    )


def test_prazo_expiracao_is_72_hours_after_creation_when_check_in_is_far():
    criado_em = datetime(2027, 1, 5, 11, 30, tzinfo=timezone(timedelta(hours=-3)))

    resultado = prazo_expiracao(criado_em, date(2027, 1, 15))

    assert resultado == datetime(2027, 1, 8, 14, 30, tzinfo=UTC)
    assert resultado.tzinfo == UTC


def test_prazo_expiracao_is_15h_in_milos_in_winter_when_check_in_is_tomorrow():
    criado_em = datetime(2027, 1, 14, 18, 0, tzinfo=UTC)

    resultado = prazo_expiracao(criado_em, date(2027, 1, 15))

    assert resultado == datetime(2027, 1, 15, 13, 0, tzinfo=UTC)


def test_prazo_expiracao_is_15h_in_milos_in_summer_when_check_in_is_tomorrow():
    criado_em = datetime(2027, 7, 14, 18, 0, tzinfo=UTC)

    resultado = prazo_expiracao(criado_em, date(2027, 7, 15))

    assert resultado == datetime(2027, 7, 15, 12, 0, tzinfo=UTC)


def test_prazo_expiracao_is_at_least_30_minutes_when_check_in_is_in_10_minutes():
    criado_em = datetime(2027, 1, 15, 12, 50, tzinfo=UTC)

    resultado = prazo_expiracao(criado_em, date(2027, 1, 15))

    assert resultado == datetime(2027, 1, 15, 13, 20, tzinfo=UTC)


def test_prazo_expiracao_is_30_minutes_when_created_after_15h_on_check_in_date():
    criado_em = datetime(2027, 1, 15, 14, 0, tzinfo=UTC)

    resultado = prazo_expiracao(criado_em, date(2027, 1, 15))

    assert resultado == datetime(2027, 1, 15, 14, 30, tzinfo=UTC)


def test_without_reservas_every_date_has_check_out_maximo_at_fim():
    check_ins = check_ins_disponiveis([uuid4(), uuid4()], [], inicio=dia(1), fim=dia(4))

    assert check_ins == [
        CheckInDisponivel(data=dia(1), check_out_maximo=dia(4)),
        CheckInDisponivel(data=dia(2), check_out_maximo=dia(4)),
        CheckInDisponivel(data=dia(3), check_out_maximo=dia(4)),
    ]


def test_date_with_every_acomodacao_occupied_is_absent():
    a, b = uuid4(), uuid4()
    periodos = [OccupiedPeriod(a, dia(2), dia(3)), OccupiedPeriod(b, dia(1), dia(3))]

    check_ins = check_ins_disponiveis([a, b], periodos, inicio=dia(1), fim=dia(4))

    assert [check_in.data for check_in in check_ins] == [dia(1), dia(3)]


def test_reserva_ends_check_out_maximo_and_frees_its_check_out_date():
    a = uuid4()
    periodos = [OccupiedPeriod(a, dia(1), dia(3))]

    check_ins = check_ins_disponiveis([a], periodos, inicio=dia(0), fim=dia(5))

    assert check_ins == [
        CheckInDisponivel(data=dia(0), check_out_maximo=dia(1)),
        CheckInDisponivel(data=dia(3), check_out_maximo=dia(5)),
        CheckInDisponivel(data=dia(4), check_out_maximo=dia(5)),
    ]


def test_fragmented_occupation_takes_the_latest_check_out_among_free_acomodacoes():
    a, b = uuid4(), uuid4()
    periodos = [OccupiedPeriod(a, dia(1), dia(3)), OccupiedPeriod(b, dia(3), dia(5))]

    check_ins = check_ins_disponiveis([a, b], periodos, inicio=dia(1), fim=dia(6))

    assert check_ins[0] == CheckInDisponivel(data=dia(1), check_out_maximo=dia(3))


def test_tipo_without_acomodacoes_has_no_check_ins():
    assert check_ins_disponiveis([], [], inicio=dia(1), fim=dia(4)) == []
