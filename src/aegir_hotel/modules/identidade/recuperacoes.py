from datetime import timedelta
from hashlib import sha256
from secrets import token_urlsafe
from typing import Annotated

from fastapi import Depends

from aegir_hotel.core.config import AppSettings
from aegir_hotel.core.emails import EmailService
from aegir_hotel.modules.identidade.domain import Usuario

VALIDADE_TOKEN = timedelta(minutes=30)


def gerar_token() -> str:
    return token_urlsafe(32)


def gerar_hash_token(token: str) -> str:
    return sha256(token.encode()).hexdigest()


class EmailRecuperacaoSenha:
    def __init__(
        self,
        emails: Annotated[EmailService, Depends()],
        settings: AppSettings,
    ) -> None:
        self._emails: EmailService = emails
        self._origin: str = settings.auth_origin

    def enviar(self, usuario: Usuario, token: str) -> None:
        # In the fragment, the token reaches neither server logs nor Referer.
        link = f"{self._origin}/redefinir-senha#token={token}"
        minutos = int(VALIDADE_TOKEN.total_seconds() // 60)

        self._emails.send(
            to=usuario.email,
            subject="Recuperação de senha do Aegir Hotel",
            body=(
                f"Olá, {usuario.nome}.\n\n"
                "Recebemos um pedido de recuperação da senha da sua conta no "
                "Aegir Hotel. Para escolher uma nova senha, acesse:\n\n"
                f"{link}\n\n"
                f"O link vale por {minutos} minutos e só pode ser usado uma vez.\n\n"
                "Se você não pediu a recuperação, ignore esta mensagem: nada muda "
                "na sua conta.\n"
            ),
        )
