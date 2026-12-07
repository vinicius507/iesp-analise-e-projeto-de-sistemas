from typing import Annotated
from uuid import UUID

from fastapi import Depends
from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError

from aegir_hotel.core.config import AppSettings
from aegir_hotel.core.emails import EmailService
from aegir_hotel.core.transactions import TransactionService
from aegir_hotel.modules.identidade.domain import Usuario
from aegir_hotel.modules.identidade.errors import (
    EmailJaCadastrado,
    NaoAutenticado,
    SenhaAtualIncorreta,
    TokenConfirmacaoEmailInvalido,
)
from aegir_hotel.modules.identidade.one_time_tokens import (
    VALIDADE_TOKEN,
    gerar_hash_token,
    gerar_token,
)
from aegir_hotel.modules.identidade.repository import (
    AlteracoesEmailRepository,
    UsuariosRepository,
)
from aegir_hotel.modules.identidade.schemas import (
    ConfirmacaoEmail,
    SolicitacaoAlteracaoEmail,
)
from aegir_hotel.modules.identidade.senhas import SenhaService

EMAIL_CONSTRAINT = "uq_usuarios_email_normalizado"


def is_email_conflict(exc: IntegrityError) -> bool:
    """Another account stored the novo e-mail after the solicitação."""

    return (
        isinstance(exc.orig, UniqueViolation)
        and exc.orig.diag.constraint_name == EMAIL_CONSTRAINT
    )


def mask_email(email: str) -> str:
    """Keep only the first character and the domain, as in `b***@example.com`."""

    local, _, domain = email.partition("@")
    return f"{local[:1]}***@{domain}"


class EmailAlteracaoEmailService:
    def __init__(
        self,
        emails: Annotated[EmailService, Depends()],
        settings: AppSettings,
    ) -> None:
        self._emails: EmailService = emails
        self._origin: str = settings.auth_origin

    def enviar_confirmacao(self, usuario: Usuario, novo_email: str, token: str) -> None:
        link = f"{self._origin}/confirmar-email#token={token}"
        minutes = int(VALIDADE_TOKEN.total_seconds() // 60)

        self._emails.send(
            to=novo_email,
            subject="Confirmação de e-mail do Aegir Hotel",
            body=(
                f"Olá, {usuario.nome}.\n\n"
                "Recebemos uma solicitação para usar este e-mail na sua conta no "
                "Aegir Hotel. Para confirmar, acesse:\n\n"
                f"{link}\n\n"
                f"O link vale por {minutes} minutos e só pode ser usado uma vez.\n\n"
                "Se você não pediu a alteração, ignore esta mensagem: nada muda "
                "na conta.\n"
            ),
        )

    def enviar_aviso(self, usuario: Usuario, novo_email: str) -> None:
        self._emails.send(
            to=usuario.email,
            subject="Alteração de e-mail da sua conta no Aegir Hotel",
            body=(
                f"Olá, {usuario.nome}.\n\n"
                "Recebemos uma solicitação para alterar o e-mail da sua conta no "
                f"Aegir Hotel para {mask_email(novo_email)}. O e-mail só muda "
                "depois da confirmação pelo novo endereço.\n\n"
                "Se você não fez essa solicitação, troque a sua senha agora: a troca "
                "cancela a alteração. Se não conseguir acessar a conta, use a "
                "recuperação de senha.\n"
            ),
        )


class AlteracaoEmailService:
    def __init__(
        self,
        usuarios: Annotated[UsuariosRepository, Depends()],
        alteracoes: Annotated[AlteracoesEmailRepository, Depends()],
        transactions: Annotated[TransactionService, Depends()],
        senhas: Annotated[SenhaService, Depends()],
        emails: Annotated[EmailAlteracaoEmailService, Depends()],
    ) -> None:
        self._usuarios: UsuariosRepository = usuarios
        self._alteracoes: AlteracoesEmailRepository = alteracoes
        self._transactions: TransactionService = transactions
        self._senhas: SenhaService = senhas
        self._emails: EmailAlteracaoEmailService = emails

    async def solicitar(
        self, usuario_id: UUID, data: SolicitacaoAlteracaoEmail
    ) -> None:
        """
        Open an alteração and send its token to the novo e-mail (ADR 0027).

        The senha atual is checked outside the transactions, as in the troca de
        senha (ADR 0026). Every solicitação invalidates the open alterações. An
        e-mail in use, even the usuário's own, opens and sends nothing. Both
        paths change the same state, so nothing tells who has an account.
        """

        async with self._transactions.begin():
            credenciais = await self._usuarios.buscar_credenciais_por_id(usuario_id)

        if credenciais is None:
            raise NaoAutenticado

        if not await self._senhas.verificar(data.senha_atual, credenciais.senha_hash):
            raise SenhaAtualIncorreta

        novo_email = data.email.lower()
        token = gerar_token()

        async with self._transactions.begin():
            await self._alteracoes.invalidar_abertas(usuario_id)
            in_use = await self._usuarios.buscar_por_email(novo_email) is not None

            if not in_use:
                await self._alteracoes.criar(
                    usuario_id=usuario_id,
                    novo_email=novo_email,
                    token_hash=gerar_hash_token(token),
                    validade=VALIDADE_TOKEN,
                )

        if not in_use:
            self._emails.enviar_confirmacao(credenciais.usuario, novo_email, token)
            self._emails.enviar_aviso(credenciais.usuario, novo_email)

    async def confirmar(self, data: ConfirmacaoEmail) -> None:
        """
        Replace the e-mail with the novo e-mail of the token, in one transaction.

        If another account has the novo e-mail, the rollback keeps the token
        open. `senha_alterada_em` does not change, so the renewal still works.
        """

        token_hash = gerar_hash_token(data.token.get_secret_value())

        try:
            async with self._transactions.begin():
                alteracao = await self._alteracoes.consumir(token_hash)

                if alteracao is None:
                    raise TokenConfirmacaoEmailInvalido

                usuario_id, novo_email = alteracao
                usuario = await self._usuarios.alterar_email(usuario_id, novo_email)

                if usuario is None:
                    raise TokenConfirmacaoEmailInvalido

                await self._alteracoes.invalidar_abertas(usuario_id)
        except IntegrityError as exc:
            if is_email_conflict(exc):
                raise EmailJaCadastrado from exc
            raise
