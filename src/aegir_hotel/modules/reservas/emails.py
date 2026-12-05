from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from fastapi import Depends

from aegir_hotel.core.emails import EmailService
from aegir_hotel.modules.identidade.domain import Usuario
from aegir_hotel.modules.reservas.domain import (
    HOTEL_TIMEZONE,
    Reserva,
    horario_check_in,
    prazo_cancelamento,
)


def format_date(value: date) -> str:
    return f"{value:%d/%m/%Y}"


def format_instant(value: datetime) -> str:
    """The instant at the hotel, as 'HH:MM de DD/MM/AAAA'."""

    local = value.astimezone(HOTEL_TIMEZONE)
    return f"{local:%H:%M} de {format_date(local.date())}"


def format_money(value: Decimal) -> str:
    """Brazilian notation: R$ 5.120,00."""

    digits = f"{value:,.2f}".translate(str.maketrans(",.", ".,"))
    return f"R$ {digits}"


class EmailConfirmacaoReservaService:
    def __init__(self, emails: Annotated[EmailService, Depends()]) -> None:
        self._emails: EmailService = emails

    def enviar(self, cliente: Usuario, reserva: Reserva) -> None:
        check_in = horario_check_in(reserva.data_check_in)
        prazo = prazo_cancelamento(reserva.data_check_in)

        self._emails.send(
            to=cliente.email,
            subject="Reserva confirmada no Aegir Hotel",
            body=(
                f"Olá, {cliente.nome}.\n\n"
                "O pagamento foi recebido e a sua reserva no Aegir Hotel está "
                "confirmada.\n\n"
                f"Acomodação: {reserva.tipo_acomodacao.nome}\n"
                f"Check-in: {format_date(reserva.data_check_in)}\n"
                f"Check-out: {format_date(reserva.data_check_out)}\n"
                f"Hóspedes: {reserva.quantidade_hospedes}\n"
                f"Valor total: {format_money(reserva.valor_total)}\n\n"
                "A acomodação fica disponível a partir das "
                f"{format_instant(check_in)}, no horário do hotel.\n\n"
                "Você pode cancelar a reserva até as "
                f"{format_instant(prazo)}, no horário do hotel. Depois desse "
                "prazo, a reserva não pode mais ser cancelada.\n"
            ),
        )
