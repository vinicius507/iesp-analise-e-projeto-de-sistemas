from datetime import datetime, timedelta
from uuid import UUID

from pydantic import EmailStr
from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core.database import DatabaseSession
from aegir_hotel.core.tables import AlteracoesEmail, RecuperacoesSenha, Usuarios
from aegir_hotel.modules.identidade.domain import Usuario, UsuarioComCredenciais

# Every read and write of a usuário skips a conta excluída (ADR 0028).
NAO_EXCLUIDO = Usuarios.excluido_em.is_(None)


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
            .on_conflict_do_nothing(
                index_elements=[func.lower(Usuarios.email)], index_where=NAO_EXCLUIDO
            )
            .returning(Usuarios)
        )
        usuario = (await self._session.scalars(stmt)).one_or_none()

        if usuario is None:
            return None
        return Usuario.model_validate(usuario, from_attributes=True)

    async def buscar_credenciais(self, email: str) -> UsuarioComCredenciais | None:
        stmt = select(Usuarios).where(func.lower(Usuarios.email) == email, NAO_EXCLUIDO)
        usuario = (await self._session.scalars(stmt)).one_or_none()

        if usuario is None:
            return None
        return self._com_credenciais(usuario)

    async def buscar_por_email(self, email: str) -> Usuario | None:
        stmt = select(Usuarios).where(func.lower(Usuarios.email) == email, NAO_EXCLUIDO)
        usuario = (await self._session.scalars(stmt)).one_or_none()

        if usuario is None:
            return None
        return Usuario.model_validate(usuario, from_attributes=True)

    async def travar_por_email(self, email: str) -> Usuario | None:
        """Lock the row of the usuário with this e-mail, as `travar` does."""

        stmt = (
            select(Usuarios)
            .where(func.lower(Usuarios.email) == email, NAO_EXCLUIDO)
            .with_for_update(key_share=True)
            .execution_options(populate_existing=True)
        )
        usuario = (await self._session.scalars(stmt)).one_or_none()

        if usuario is None:
            return None
        return Usuario.model_validate(usuario, from_attributes=True)

    async def buscar_por_id(self, usuario_id: UUID) -> Usuario | None:
        stmt = select(Usuarios).where(Usuarios.id == usuario_id, NAO_EXCLUIDO)
        usuario = (await self._session.scalars(stmt)).one_or_none()

        if usuario is None:
            return None
        return Usuario.model_validate(usuario, from_attributes=True)

    async def buscar_credenciais_por_id(
        self, usuario_id: UUID
    ) -> UsuarioComCredenciais | None:
        stmt = select(Usuarios).where(Usuarios.id == usuario_id, NAO_EXCLUIDO)
        usuario = (await self._session.scalars(stmt)).one_or_none()

        if usuario is None:
            return None
        return self._com_credenciais(usuario)

    async def travar(self, usuario_id: UUID) -> datetime | None:
        """
        Lock the usuário row and return its `senha_alterada_em`.

        Every flow that writes locks this row first, then the recuperações and
        the alterações de e-mail, so two flows never wait on each other in a
        cycle. `FOR NO KEY UPDATE` does not block the foreign keys to the row.
        """

        stmt = (
            select(Usuarios.senha_alterada_em)
            .where(Usuarios.id == usuario_id, NAO_EXCLUIDO)
            .with_for_update(key_share=True)
        )
        return (await self._session.scalars(stmt)).one_or_none()

    async def travar_para_exclusao(
        self, usuario_id: UUID
    ) -> UsuarioComCredenciais | None:
        """
        Lock the usuário row for the exclusão de conta and return it as read
        under the lock.

        `FOR UPDATE` also blocks the foreign keys to the row and the locks of
        `travar_contra_exclusao`: no flow of the usuário writes meanwhile.
        """

        stmt = (
            select(Usuarios)
            .where(Usuarios.id == usuario_id, NAO_EXCLUIDO)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        usuario = (await self._session.scalars(stmt)).one_or_none()

        if usuario is None:
            return None
        return self._com_credenciais(usuario)

    async def travar_contra_exclusao(self, usuario_id: UUID) -> bool:
        """
        Lock the usuário row against an exclusão de conta; False when excluded.

        `FOR KEY SHARE` conflicts only with the `FOR UPDATE` of the exclusão:
        other flows of the usuário, such as the troca de senha, do not wait.
        """

        stmt = (
            select(Usuarios.id)
            .where(Usuarios.id == usuario_id, NAO_EXCLUIDO)
            .with_for_update(read=True, key_share=True)
        )
        return (await self._session.scalars(stmt)).one_or_none() is not None

    async def encerrar(self, usuario_id: UUID, senha_hash: str) -> None:
        """
        Mark the conta as excluída and replace the senha hash (ADR 0028).

        The nome, the e-mail and `criado_em` stay with the reservas.
        """

        _ = await self._session.execute(
            update(Usuarios)
            .where(Usuarios.id == usuario_id, NAO_EXCLUIDO)
            .values(
                senha_hash=senha_hash, excluido_em=func.now(), atualizado_em=func.now()
            )
        )

    async def alterar_nome(self, usuario_id: UUID, nome: str) -> Usuario | None:
        stmt = (
            update(Usuarios)
            .where(Usuarios.id == usuario_id, NAO_EXCLUIDO)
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
            .where(Usuarios.id == usuario_id, NAO_EXCLUIDO)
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

    async def alterar_email(self, usuario_id: UUID, email: str) -> UUID | None:
        """
        Store the new e-mail and return the id; None for a conta excluída.
        Another account with the e-mail raises `IntegrityError`.
        """

        stmt = (
            update(Usuarios)
            .where(Usuarios.id == usuario_id, NAO_EXCLUIDO)
            .values(email=email, atualizado_em=func.now())
            .returning(Usuarios.id)
        )
        return (await self._session.scalars(stmt)).one_or_none()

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

    async def buscar_usuario_id(self, token_hash: str) -> UUID | None:
        """Read the usuário of the token without a lock, to lock the usuário first."""

        stmt = select(RecuperacoesSenha.usuario_id).where(
            RecuperacoesSenha.token_hash == token_hash
        )
        return (await self._session.scalars(stmt)).one_or_none()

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

    async def apagar_do_usuario(self, usuario_id: UUID) -> None:
        _ = await self._session.execute(
            delete(RecuperacoesSenha).where(RecuperacoesSenha.usuario_id == usuario_id)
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

    async def buscar_usuario_id(self, token_hash: str) -> UUID | None:
        """Read the usuário of the token without a lock, to lock the usuário first."""

        stmt = select(AlteracoesEmail.usuario_id).where(
            AlteracoesEmail.token_hash == token_hash
        )
        return (await self._session.scalars(stmt)).one_or_none()

    async def consumir(self, token_hash: str) -> str | None:
        """Mark the open alteração as used; return its novo e-mail."""

        stmt = (
            update(AlteracoesEmail)
            .where(
                AlteracoesEmail.token_hash == token_hash,
                AlteracoesEmail.utilizado_em.is_(None),
                AlteracoesEmail.expira_em > func.now(),
            )
            .values(utilizado_em=func.now())
            .returning(AlteracoesEmail.novo_email)
        )
        return (await self._session.scalars(stmt)).one_or_none()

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

    async def apagar_do_usuario(self, usuario_id: UUID) -> None:
        _ = await self._session.execute(
            delete(AlteracoesEmail).where(AlteracoesEmail.usuario_id == usuario_id)
        )
