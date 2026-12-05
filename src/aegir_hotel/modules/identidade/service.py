from typing import Annotated
from uuid import UUID

from fastapi import Depends

from aegir_hotel.core.transactions import TransactionService
from aegir_hotel.modules.identidade.domain import Usuario
from aegir_hotel.modules.identidade.errors import (
    CredenciaisInvalidas,
    EmailJaCadastrado,
    NaoAutenticado,
)
from aegir_hotel.modules.identidade.repository import UsuariosRepository
from aegir_hotel.modules.identidade.schemas import (
    AutenticacaoUsuario,
    CadastroUsuario,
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
    ) -> None:
        self._repository: UsuariosRepository = repository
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
