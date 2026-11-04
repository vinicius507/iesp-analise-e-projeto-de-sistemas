from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends

from aegir_hotel.core.transactions import TransactionService
from aegir_hotel.modules.identidade.domain import Usuario
from aegir_hotel.modules.identidade.errors import (
    CredenciaisInvalidas,
    EmailJaCadastrado,
    NaoAutenticado,
    TokenRecuperacaoInvalido,
)
from aegir_hotel.modules.identidade.recuperacoes import (
    VALIDADE_TOKEN,
    EmailRecuperacaoSenha,
    gerar_hash_token,
    gerar_token,
)
from aegir_hotel.modules.identidade.repository import (
    RecuperacoesSenhaRepository,
    UsuariosRepository,
)
from aegir_hotel.modules.identidade.schemas import (
    AutenticacaoUsuario,
    CadastroUsuario,
    RedefinicaoSenha,
)
from aegir_hotel.modules.identidade.senhas import SenhaService


class IdentidadeService:
    def __init__(
        self,
        repository: Annotated[UsuariosRepository, Depends()],
        transactions: Annotated[TransactionService, Depends()],
        senhas: Annotated[SenhaService, Depends()],
        recuperacoes: Annotated[RecuperacoesSenhaRepository, Depends()],
        email_recuperacao: Annotated[EmailRecuperacaoSenha, Depends()],
    ) -> None:
        self._repository: UsuariosRepository = repository
        self._transactions: TransactionService = transactions
        self._senhas: SenhaService = senhas
        self._recuperacoes: RecuperacoesSenhaRepository = recuperacoes
        self._email_recuperacao: EmailRecuperacaoSenha = email_recuperacao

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

    async def autenticar(self, data: AutenticacaoUsuario) -> Usuario:
        credenciais = await self._repository.buscar_credenciais(data.email.lower())
        senha_confere = await self._senhas.verificar(
            data.senha,
            credenciais.senha_hash if credenciais is not None else None,
        )

        if credenciais is None or not senha_confere:
            raise CredenciaisInvalidas
        return credenciais.usuario

    async def solicitar_recuperacao_senha(self, email: str) -> None:
        token = gerar_token()

        async with self._transactions.begin():
            usuario = await self._repository.buscar_por_email(email.lower())

            if usuario is not None:
                await self._recuperacoes.criar(
                    usuario_id=usuario.id,
                    token_hash=gerar_hash_token(token),
                    validade=VALIDADE_TOKEN,
                )

        if usuario is not None:
            self._email_recuperacao.enviar(usuario, token)

    async def redefinir_senha(self, data: RedefinicaoSenha) -> None:
        senha_hash = await self._senhas.gerar_hash(data.senha)
        token_hash = gerar_hash_token(data.token.get_secret_value())

        async with self._transactions.begin():
            usuario_id = await self._recuperacoes.consumir(token_hash)

            if usuario_id is None:
                raise TokenRecuperacaoInvalido

            await self._repository.alterar_senha(usuario_id, senha_hash)
            await self._recuperacoes.invalidar_abertas(usuario_id)

    async def renovar(self, usuario_id: UUID, emitido_em: datetime) -> Usuario:
        credenciais = await self._repository.buscar_credenciais_por_id(usuario_id)

        if credenciais is None:
            raise NaoAutenticado

        # The JWT iat has a precision of seconds.
        if emitido_em < credenciais.senha_alterada_em.replace(microsecond=0):
            raise NaoAutenticado
        return credenciais.usuario
