from typing import Annotated
from uuid import UUID

from fastapi import Depends

from aegir_hotel.core.transactions import (
    TransactionService,
    UniqueConstraintViolationError,
)
from aegir_hotel.modules.identity.domain import (
    IdentificacaoUsuario,
    UsuarioAutenticado,
)
from aegir_hotel.modules.identity.errors import (
    CredenciaisInvalidas,
    EmailJaCadastrado,
    NaoAutorizado,
)
from aegir_hotel.modules.identity.repository import UsuariosRepository
from aegir_hotel.modules.identity.schema import AutenticacaoUsuario, CadastroUsuario
from aegir_hotel.modules.identity.senhas import SenhaService


class IdentidadeService:
    def __init__(
        self,
        repository: Annotated[UsuariosRepository, Depends()],
        transactions: Annotated[TransactionService, Depends()],
        senhas: Annotated[SenhaService, Depends()],
    ) -> None:
        self._repository: UsuariosRepository = repository
        self._transactions: TransactionService = transactions
        self._senhas: SenhaService = senhas

    async def cadastrar(self, data: CadastroUsuario) -> IdentificacaoUsuario:
        senha_hash = await self._senhas.gerar_hash(data.senha)

        try:
            async with self._transactions.begin():
                return await self._repository.criar(
                    nome=data.nome,
                    email=data.email.lower(),
                    senha_hash=senha_hash,
                )
        except UniqueConstraintViolationError as exc:
            if exc.constraint == "uq_usuarios_email_normalizado":
                raise EmailJaCadastrado from exc
            raise

    async def autenticar(self, data: AutenticacaoUsuario) -> UsuarioAutenticado:
        credenciais = await self._repository.buscar_credenciais(data.email.lower())

        senha_confere = await self._senhas.verificar(
            data.senha,
            credenciais.senha_hash if credenciais is not None else None,
        )

        if credenciais is None or not senha_confere:
            raise CredenciaisInvalidas
        return UsuarioAutenticado(
            id=credenciais.usuario_id,
            nome=credenciais.nome,
            email=credenciais.email,
        )

    async def identificar(self, usuario_id: UUID) -> UsuarioAutenticado:
        usuario = await self._repository.identificar(usuario_id)

        if usuario is None:
            raise NaoAutorizado
        return usuario
