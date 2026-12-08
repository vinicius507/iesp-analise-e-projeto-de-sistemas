from collections.abc import Sequence
from typing import Annotated

from fastapi import Depends

from aegir_hotel.core.emails import EmailService
from aegir_hotel.modules.identidade.domain import Usuario
from aegir_hotel.modules.reservas.domain import Reserva, format_estadia


class EmailExclusaoContaService:
    def __init__(self, emails: Annotated[EmailService, Depends()]) -> None:
        self._emails: EmailService = emails

    def enviar(self, usuario: Usuario, canceladas: Sequence[Reserva]) -> None:
        """The farewell to the e-mail of the conta, with the reservas cancelled."""

        body = (
            f"Olá, {usuario.nome}.\n\n"
            "A sua conta no Aegir Hotel foi excluída. Não é mais possível entrar "
            "no site com este e-mail e esta senha.\n\n"
        )
        if canceladas:
            stays = "".join(
                f"- {format_estadia(reserva)}\n"
                for reserva in sorted(canceladas, key=lambda r: (r.data_check_in, r.id))
            )
            body += f"As reservas pendentes a seguir foram canceladas:\n{stays}\n"
        body += (
            "O hotel mantém o nome, o e-mail e o histórico das reservas. Para "
            "voltar a reservar, faça um novo cadastro.\n"
        )

        self._emails.send(
            to=usuario.email, subject="Conta excluída no Aegir Hotel", body=body
        )
