from collections.abc import Sequence
from typing import Annotated

from fastapi import Depends

from aegir_hotel.core.emails import EmailService
from aegir_hotel.modules.identidade.domain import Usuario
from aegir_hotel.modules.reservas.domain import Reserva, format_date


class EmailExclusaoContaService:
    def __init__(self, emails: Annotated[EmailService, Depends()]) -> None:
        self._emails: EmailService = emails

    def enviar(self, usuario: Usuario, canceladas: Sequence[Reserva]) -> None:
        """The farewell to the e-mail of the conta, with the reservas cancelled."""

        body = (
            f"Olá, {usuario.nome}.\n\n"
            "A sua conta no Aegir Hotel foi excluída. Este e-mail e a senha não "
            "entram mais no site.\n\n"
        )
        if canceladas:
            estadias = "".join(
                f"- {_estadia(reserva)}\n"
                for reserva in sorted(canceladas, key=lambda r: (r.data_check_in, r.id))
            )
            body += f"As reservas pendentes a seguir foram canceladas:\n{estadias}\n"
        body += (
            "O hotel guarda o nome, o e-mail e o histórico das reservas. Para "
            "voltar a reservar, faça um novo cadastro.\n"
        )

        self._emails.send(
            to=usuario.email, subject="Conta excluída no Aegir Hotel", body=body
        )


def _estadia(reserva: Reserva) -> str:
    inicio = format_date(reserva.data_check_in)
    fim = format_date(reserva.data_check_out)
    return f"{reserva.tipo_acomodacao.nome}, {inicio} a {fim}"
