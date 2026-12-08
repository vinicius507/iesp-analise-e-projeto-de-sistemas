from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends

from aegir_hotel.core.config import AppSettings
from aegir_hotel.core.emails import EmailService
from aegir_hotel.core.transactions import TransactionService
from aegir_hotel.modules.identidade.domain import Usuario
from aegir_hotel.modules.identidade.errors import TokenRecuperacaoInvalido
from aegir_hotel.modules.identidade.one_time_tokens import (
    VALIDADE_TOKEN,
    gerar_hash_token,
    gerar_token,
)
from aegir_hotel.modules.identidade.repository import (
    AlteracoesEmailRepository,
    RecuperacoesSenhaRepository,
    UsuariosRepository,
)
from aegir_hotel.modules.identidade.schemas import RedefinicaoSenha
from aegir_hotel.modules.identidade.senhas import SenhaService


class EmailRecuperacaoSenhaService:
    def __init__(
        self,
        emails: Annotated[EmailService, Depends()],
        settings: AppSettings,
    ) -> None:
        self._emails: EmailService = emails
        self._origin: str = settings.auth_origin

    def enviar(self, usuario: Usuario, token: str) -> None:
        link = f"{self._origin}/redefinir-senha#token={token}"
        minutes = int(VALIDADE_TOKEN.total_seconds() // 60)

        self._emails.send(
            to=usuario.email,
            subject="Recuperação de senha do Aegir Hotel",
            body=(
                f"Olá, {usuario.nome}.\n\n"
                "Recebemos um pedido de recuperação da senha da sua conta no "
                "Aegir Hotel. Para escolher uma nova senha, acesse:\n\n"
                f"{link}\n\n"
                f"O link vale por {minutes} minutos e só pode ser usado uma vez.\n\n"
                "Se você não pediu a recuperação, ignore esta mensagem: nada muda "
                "na sua conta.\n"
            ),
        )


class RecuperacaoSenhaService:
    def __init__(
        self,
        usuarios: Annotated[UsuariosRepository, Depends()],
        recuperacoes: Annotated[RecuperacoesSenhaRepository, Depends()],
        alteracoes: Annotated[AlteracoesEmailRepository, Depends()],
        transactions: Annotated[TransactionService, Depends()],
        senhas: Annotated[SenhaService, Depends()],
        emails: Annotated[EmailRecuperacaoSenhaService, Depends()],
    ) -> None:
        self._usuarios: UsuariosRepository = usuarios
        self._recuperacoes: RecuperacoesSenhaRepository = recuperacoes
        self._alteracoes: AlteracoesEmailRepository = alteracoes
        self._transactions: TransactionService = transactions
        self._senhas: SenhaService = senhas
        self._emails: EmailRecuperacaoSenhaService = emails

    async def solicitar(self, email: str) -> None:
        """
        Open a recuperação and send its token to the e-mail of the account.

        The lock waits for a confirmação de e-mail in progress. If it replaces
        this e-mail, nothing is opened and the link never reaches that e-mail.
        """

        token = gerar_token()

        async with self._transactions.begin():
            usuario = await self._usuarios.travar_por_email(email.lower())

            if usuario is not None:
                await self._recuperacoes.criar(
                    usuario_id=usuario.id,
                    token_hash=gerar_hash_token(token),
                    validade=VALIDADE_TOKEN,
                )

        if usuario is not None:
            self._emails.enviar(usuario, token)

    async def redefinir(self, data: RedefinicaoSenha) -> None:
        """
        Replace the senha and invalidate the open tokens of the usuário.

        The usuário is locked before the token, as in every flow that writes. A
        removed usuário takes its recuperações with it, so `consumir` finds none.
        """

        senha_hash = await self._senhas.gerar_hash(data.senha)
        token_hash = gerar_hash_token(data.token.get_secret_value())

        async with self._transactions.begin():
            usuario_id = await self._recuperacoes.buscar_usuario_id(token_hash)

            if usuario_id is None:
                raise TokenRecuperacaoInvalido

            _ = await self._usuarios.travar(usuario_id)

            if await self._recuperacoes.consumir(token_hash) is None:
                raise TokenRecuperacaoInvalido

            _ = await self._usuarios.alterar_senha(
                usuario_id, senha_hash, datetime.now(UTC)
            )
            await self._recuperacoes.invalidar_abertas(usuario_id)
            await self._alteracoes.invalidar_abertas(usuario_id)
