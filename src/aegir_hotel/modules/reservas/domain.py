from collections.abc import Sequence
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from enum import StrEnum
from typing import ClassVar, NamedTuple
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, computed_field

HOTEL_TIMEZONE = ZoneInfo("Europe/Athens")


def today() -> date:
    """Today at the hotel."""

    return datetime.now(HOTEL_TIMEZONE).date()


def format_date(value: date) -> str:
    return f"{value:%d/%m/%Y}"


def valor_total(
    diaria_contratada: Decimal, data_check_in: date, data_check_out: date
) -> Decimal:
    """Nights times the contracted diária; the check-out is not a night."""

    return diaria_contratada * (data_check_out - data_check_in).days


class StatusReserva(StrEnum):
    PENDENTE = "PENDENTE"
    CONFIRMADA = "CONFIRMADA"
    CANCELADA = "CANCELADA"


class TipoAcomodacaoReservado(BaseModel):
    codigo: str = Field(description="Código do tipo de acomodação reservado.")
    nome: str = Field(description="Nome do tipo de acomodação reservado.")
    foto_url: str = Field(description="Endereço da foto do tipo de acomodação.")

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


class Reserva(BaseModel):
    id: UUID = Field(description="Identificador da reserva.")
    status: StatusReserva = Field(description="Status da reserva.")
    data_check_in: date = Field(description="Data de entrada, a primeira noite.")
    data_check_out: date = Field(description="Data de saída, que não conta como noite.")
    quantidade_hospedes: int = Field(
        description="Número de pessoas que ocupam a acomodação durante a estadia."
    )
    diaria_contratada: Decimal = Field(
        description=(
            "Preço por noite acordado na reserva, em reais, como string decimal "
            "com 2 casas."
        )
    )
    tipo_acomodacao: TipoAcomodacaoReservado = Field(
        description="Tipo da acomodação reservada."
    )

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    @computed_field(
        description=(
            "Valor da estadia: noites vezes a diária contratada, em reais, como "
            "string decimal com 2 casas."
        )
    )
    @property
    def valor_total(self) -> Decimal:
        return valor_total(
            self.diaria_contratada, self.data_check_in, self.data_check_out
        )


def format_estadia(reserva: Reserva) -> str:
    """The stay of the reserva, as 'Tipo, DD/MM/AAAA a DD/MM/AAAA'."""

    check_in = format_date(reserva.data_check_in)
    check_out = format_date(reserva.data_check_out)
    return f"{reserva.tipo_acomodacao.nome}, {check_in} a {check_out}"


def horario_check_in(data_check_in: date) -> datetime:
    """When the cliente may occupy the acomodação: 15h of the check-in date."""

    return datetime.combine(data_check_in, time(15), tzinfo=HOTEL_TIMEZONE)


def prazo_cancelamento(data_check_in: date) -> datetime:
    """Until when the cliente cancels a confirmed reserva: 72 hours before check-in."""

    return horario_check_in(data_check_in).astimezone(UTC) - timedelta(hours=72)


def prazo_expiracao(criado_em: datetime, data_check_in: date) -> datetime:
    """
    Until when a pending reserva can be paid before the sistema cancels it:
    72 hours after creation or the horário de check-in, whichever comes first,
    with a minimum of 30 minutes.
    """

    criado_utc = criado_em.astimezone(UTC)
    return max(
        criado_utc + timedelta(minutes=30),
        min(
            criado_utc + timedelta(hours=72),
            horario_check_in(data_check_in).astimezone(UTC),
        ),
    )


class OccupiedPeriod(NamedTuple):
    """The period a reserva not cancelled holds an acomodação: [check-in, check-out)."""

    acomodacao_id: UUID
    data_check_in: date
    data_check_out: date


class CheckInDisponivel(BaseModel):
    data: date = Field(description="Data de check-in possível.")
    check_out_maximo: date = Field(
        description=(
            "Data de check-out mais distante a partir deste check-in, até o fim do "
            "período consultado."
        )
    )

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


def check_out_maximo(
    periodos: Sequence[OccupiedPeriod], data: date, fim: date
) -> date | None:
    """
    Latest check-out of one acomodação from the check-in on `data`: the start of
    its next occupied period, up to `fim`; None when the night of `data` is occupied.
    """

    limite = fim
    for periodo in periodos:
        if periodo.data_check_in <= data < periodo.data_check_out:
            return None
        if data < periodo.data_check_in < limite:
            limite = periodo.data_check_in
    return limite


def check_ins_disponiveis(
    acomodacao_ids: Sequence[UUID],
    periodos: Sequence[OccupiedPeriod],
    *,
    inicio: date,
    fim: date,
) -> list[CheckInDisponivel]:
    """
    Each date in [inicio, fim) with a free acomodação that night, with the latest
    check-out among the free ones, never after `fim`.
    """

    por_acomodacao: dict[UUID, list[OccupiedPeriod]] = {
        id_: [] for id_ in acomodacao_ids
    }
    for periodo in periodos:
        por_acomodacao.setdefault(periodo.acomodacao_id, []).append(periodo)

    check_ins: list[CheckInDisponivel] = []
    for n in range((fim - inicio).days):
        data = inicio + timedelta(days=n)
        limites = [
            limite
            for acomodacao_id in acomodacao_ids
            if (limite := check_out_maximo(por_acomodacao[acomodacao_id], data, fim))
            is not None
        ]
        if limites:
            check_ins.append(
                CheckInDisponivel(data=data, check_out_maximo=max(limites))
            )
    return check_ins
