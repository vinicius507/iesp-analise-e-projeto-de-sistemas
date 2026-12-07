from datetime import datetime, timedelta
from uuid import UUID

from pydantic import EmailStr
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core.database import DatabaseSession
from aegir_hotel.core.tables import AlteracoesEmail, RecuperacoesSenha, Usuarios
from aegir_hotel.modules.identidade.domain import Usuario, UsuarioComCredenciais


class UsuariosRepository:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    async def criar(
        self,
        *,
        nome: str,
        email: EmailStr,
        senha_hash: str,
    ) -> Usuario | None:
        stmt = (
            insert(Usuarios)
            .values(nome=nome, email=email, senha_hash=senha_hash)
            .on_conflict_do_nothing(index_elements=[func.lower(Usuarios.email)])
            .returning(Usuarios)
        )
        usuario = (await self._session.scalars(stmt)).one_or_none()

        if usuario is None:
            return None
        return Usuario.model_validate(usuario, from_attributes=True)

    async def buscar_credenciais(self, email: str) -> UsuarioComCredenciais | None:
        stmt = select(Usuarios).where(func.lower(Usuarios.email) == email)
        usuario = (await self._session.scalars(stmt)).one_or_none()

        if usuario is None:
            return None
        return self._com_credenciais(usuario)

    async def buscar_por_email(self, email: str) -> Usuario | None:
        stmt = select(Usuarios).where(func.lower(Usuarios.email) == email)
        usuario = (await self._session.scalars(stmt)).one_or_none()

        if usuario is None:
            return None
        return Usuario.model_validate(usuario, from_attributes=True)

    async def buscar_por_id(self, usuario_id: UUID) -> Usuario | None:
        usuario = await self._session.get(Usuarios, usuario_id)

        if usuario is None:
            return None
        return Usuario.model_validate(usuario, from_attributes=True)

    async def buscar_credenciais_por_id(
        self, usuario_id: UUID
    ) -> UsuarioComCredenciais | None:
        usuario = await self._session.get(Usuarios, usuario_id)

        if usuario is None:
            return None
        return self._com_credenciais(usuario)

    async def alterar_nome(self, usuario_id: UUID, nome: str) -> Usuario | None:
        stmt = (
            update(Usuarios)
            .where(Usuarios.id == usuario_id)
            .values(nome=nome, atualizado_em=func.now())
            .returning(Usuarios)
        )
        usuario = (await self._session.scalars(stmt)).one_or_none()

        if usuario is None:
            return None
        return Usuario.model_validate(usuario, from_attributes=True)

    async def alterar_senha(
        self, usuario_id: UUID, senha_hash: str, alterada_em: datetime
    ) -> Usuario | None:
        """
        Store the new senha hash, with `alterada_em` in both instants.

        The refresh check compares `senha_alterada_em` with the `iat` of the
        tokens, so the instant comes from the application clock (ADR 0026).
        """

        stmt = (
            update(Usuarios)
            .where(Usuarios.id == usuario_id)
            .values(
                senha_hash=senha_hash,
                senha_alterada_em=alterada_em,
                atualizado_em=alterada_em,
            )
            .returning(Usuarios)
        )
        usuario = (await self._session.scalars(stmt)).one_or_none()

        if usuario is None:
            return None
        return Usuario.model_validate(usuario, from_attributes=True)

    async def alterar_email(self, usuario_id: UUID, email: str) -> Usuario | None:
        """
        Store the new e-mail; another account with it raises `IntegrityError`.
        """

        stmt = (
            update(Usuarios)
            .where(Usuarios.id == usuario_id)
            .values(email=email, atualizado_em=func.now())
            .returning(Usuarios)
        )
        usuario = (await self._session.scalars(stmt)).one_or_none()

        if usuario is None:
            return None
        return Usuario.model_validate(usuario, from_attributes=True)

    def _com_credenciais(self, usuario: Usuarios) -> UsuarioComCredenciais:
        return UsuarioComCredenciais(
            usuario=Usuario.model_validate(usuario, from_attributes=True),
            senha_hash=usuario.senha_hash,
            senha_alterada_em=usuario.senha_alterada_em,
        )


class RecuperacoesSenhaRepository:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    async def criar(
        self,
        *,
        usuario_id: UUID,
        token_hash: str,
        validade: timedelta,
    ) -> None:
        _ = await self._session.execute(
            insert(RecuperacoesSenha).values(
                usuario_id=usuario_id,
                token_hash=token_hash,
                expira_em=func.now() + validade,
            )
        )

    async def consumir(self, token_hash: str) -> UUID | None:
        stmt = (
            update(RecuperacoesSenha)
            .where(
                RecuperacoesSenha.token_hash == token_hash,
                RecuperacoesSenha.utilizado_em.is_(None),
                RecuperacoesSenha.expira_em > func.now(),
            )
            .values(utilizado_em=func.now())
            .returning(RecuperacoesSenha.usuario_id)
        )
        return (await self._session.scalars(stmt)).one_or_none()

    async def invalidar_abertas(self, usuario_id: UUID) -> None:
        _ = await self._session.execute(
            update(RecuperacoesSenha)
            .where(
                RecuperacoesSenha.usuario_id == usuario_id,
                RecuperacoesSenha.utilizado_em.is_(None),
                RecuperacoesSenha.expira_em > func.now(),
            )
            .values(expira_em=func.now())
        )


class AlteracoesEmailRepository:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    async def criar(
        self,
        *,
        usuario_id: UUID,
        novo_email: str,
        token_hash: str,
        validade: timedelta,
    ) -> None:
        _ = await self._session.execute(
            insert(AlteracoesEmail).values(
                usuario_id=usuario_id,
                novo_email=novo_email,
                token_hash=token_hash,
                expira_em=func.now() + validade,
            )
        )

    async def consumir(self, token_hash: str) -> tuple[UUID, str] | None:
        """Mark the open alteração as used; return its usuário and novo e-mail."""

        stmt = (
            update(AlteracoesEmail)
            .where(
                AlteracoesEmail.token_hash == token_hash,
                AlteracoesEmail.utilizado_em.is_(None),
                AlteracoesEmail.expira_em > func.now(),
            )
            .values(utilizado_em=func.now())
            .returning(AlteracoesEmail.usuario_id, AlteracoesEmail.novo_email)
        )
        row = (await self._session.execute(stmt)).one_or_none()

        if row is None:
            return None
        usuario_id, novo_email = row
        return usuario_id, novo_email

    async def invalidar_abertas(self, usuario_id: UUID) -> None:
        _ = await self._session.execute(
            update(AlteracoesEmail)
            .where(
                AlteracoesEmail.usuario_id == usuario_id,
                AlteracoesEmail.utilizado_em.is_(None),
                AlteracoesEmail.expira_em > func.now(),
            )
            .values(expira_em=func.now())
        )
