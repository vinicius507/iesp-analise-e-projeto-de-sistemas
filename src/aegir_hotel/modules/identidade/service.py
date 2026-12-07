from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends

from aegir_hotel.core.transactions import TransactionService
from aegir_hotel.modules.identidade.domain import (
    Senha,
    Usuario,
    UsuarioComCredenciais,
)
from aegir_hotel.modules.identidade.errors import (
    CredenciaisInvalidas,
    EmailJaCadastrado,
    NaoAutenticado,
    SenhaAtualIncorreta,
)
from aegir_hotel.modules.identidade.repository import (
    AlteracoesEmailRepository,
    RecuperacoesSenhaRepository,
    UsuariosRepository,
)
from aegir_hotel.modules.identidade.schemas import (
    AlteracaoNome,
    AutenticacaoUsuario,
    CadastroUsuario,
    TrocaSenha,
)
from aegir_hotel.modules.identidade.senhas import SenhaService
from aegir_hotel.modules.identidade.tokens import (
    AuthTokens,
    InvalidTokenError,
    TokensService,
)


class IdentidadeService:
    def __init__(
        self,
        repository: Annotated[UsuariosRepository, Depends()],
        transactions: Annotated[TransactionService, Depends()],
        senhas: Annotated[SenhaService, Depends()],
        tokens: Annotated[TokensService, Depends()],
        recuperacoes: Annotated[RecuperacoesSenhaRepository, Depends()],
        alteracoes: Annotated[AlteracoesEmailRepository, Depends()],
    ) -> None:
        self._repository: UsuariosRepository = repository
        self._recuperacoes: RecuperacoesSenhaRepository = recuperacoes
        self._alteracoes: AlteracoesEmailRepository = alteracoes
        self._transactions: TransactionService = transactions
        self._senhas: SenhaService = senhas
        self._tokens: TokensService = tokens

    async def buscar_usuario(self, usuario_id: UUID) -> Usuario | None:
        """
        Public read of a usuário for other modules (ADR 0022).

        Read only: the caller's transaction, if any, covers the query.
        """

        return await self._repository.buscar_por_id(usuario_id)

    async def cadastrar(self, data: CadastroUsuario) -> Usuario:
        senha_hash = await self._senhas.gerar_hash(data.senha)

        async with self._transactions.begin():
            usuario = await self._repository.criar(
                nome=data.nome,
                email=data.email.lower(),
                senha_hash=senha_hash,
            )

        if usuario is None:
            raise EmailJaCadastrado
        return usuario

    async def autenticar(self, data: AutenticacaoUsuario) -> AuthTokens:
        credenciais = await self._repository.buscar_credenciais(data.email.lower())
        senha_confere = await self._senhas.verificar(
            data.senha,
            credenciais.senha_hash if credenciais is not None else None,
        )

        if credenciais is None or not senha_confere:
            raise CredenciaisInvalidas
        return self._tokens.sign(credenciais.usuario)

    async def renovar(self, refresh_token: str | None) -> AuthTokens:
        try:
            token = self._tokens.validate_refresh(refresh_token)
        except InvalidTokenError as exc:
            raise NaoAutenticado from exc

        credenciais = await self._repository.buscar_credenciais_por_id(token.usuario_id)

        if credenciais is None:
            raise NaoAutenticado

        if token.emitido_em < credenciais.senha_alterada_em.replace(microsecond=0):
            raise NaoAutenticado
        return self._tokens.sign(credenciais.usuario)

    async def alterar_nome(
        self, usuario_id: UUID, data: AlteracaoNome
    ) -> tuple[Usuario, AuthTokens]:
        """Change the nome and sign a new pair, so the session shows it (ADR 0026)."""

        async with self._transactions.begin():
            usuario = await self._repository.alterar_nome(usuario_id, data.nome)

        if usuario is None:
            raise NaoAutenticado
        return usuario, self._tokens.sign(usuario)

    async def conferir_senha(
        self, usuario_id: UUID, senha_atual: Senha
    ) -> UsuarioComCredenciais:
        """
        Check the senha atual of the usuário and return the credenciais read.

        The read has its own short transaction: no connection waits on Argon2.
        """

        async with self._transactions.begin():
            credenciais = await self._repository.buscar_credenciais_por_id(usuario_id)

        if credenciais is None:
            raise NaoAutenticado

        if not await self._senhas.verificar(senha_atual, credenciais.senha_hash):
            raise SenhaAtualIncorreta
        return credenciais

    async def trocar_senha(self, usuario_id: UUID, data: TrocaSenha) -> AuthTokens:
        """
        Change the senha and keep the session of whoever changed it (ADR 0026).

        The senha atual is checked first, so a wrong one costs a single Argon2.
        The new pair and `senha_alterada_em` share one instant, so the refresh
        check of ADR 0018 accepts the new refresh and refuses the older ones.
        Open alterações de e-mail stop working, as the aviso promises (ADR 0027).
        The update of the senha locks the usuário first, as in every flow that
        writes, so it never waits in a cycle with a confirmação de e-mail.
        """

        _ = await self.conferir_senha(usuario_id, data.senha_atual)
        senha_hash = await self._senhas.gerar_hash(data.senha_nova)
        now = datetime.now(UTC)

        async with self._transactions.begin():
            usuario = await self._repository.alterar_senha(usuario_id, senha_hash, now)

            if usuario is None:
                raise NaoAutenticado

            await self._recuperacoes.invalidar_abertas(usuario_id)
            await self._alteracoes.invalidar_abertas(usuario_id)
        return self._tokens.sign(usuario, now=now)
