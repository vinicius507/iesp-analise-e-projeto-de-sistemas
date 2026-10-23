from datetime import datetime
from uuid import UUID

from pydantic import EmailStr
from sqlmodel import col, func, select
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel.sql.expression import Select

from aegir_hotel.core.database import DatabaseSession
from aegir_hotel.modules.identity.domain import CredenciaisUsuario, IdentificacaoUsuario
from aegir_hotel.modules.identity.models import UsuarioEntity


class UsuariosRepository:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    async def criar(
        self,
        *,
        nome: str,
        email: EmailStr,
        senha_hash: str,
    ) -> IdentificacaoUsuario:
        usuario = UsuarioEntity(nome=nome, email=email, senha_hash=senha_hash)

        self._session.add(usuario)
        await self._session.flush()

        return IdentificacaoUsuario(
            id=usuario.id,
            nome=usuario.nome,
            email=usuario.email,
            criado_em=usuario.criado_em,
            atualizado_em=usuario.atualizado_em,
        )

    async def buscar_credenciais(self, email: str) -> CredenciaisUsuario | None:
        stmt = select(UsuarioEntity.id, UsuarioEntity.senha_hash)
        stmt = stmt.where(func.lower(UsuarioEntity.email) == email)
        result = await self._session.exec(stmt)

        row = result.one_or_none()
        if row is None:
            return None
        return CredenciaisUsuario(usuario_id=row[0], senha_hash=row[1])

    async def identificar(self, usuario_id: UUID) -> IdentificacaoUsuario | None:
        stmt = Select[UUID, str, str, datetime, datetime](
            col(UsuarioEntity.id),
            col(UsuarioEntity.nome),
            col(UsuarioEntity.email),
            col(UsuarioEntity.criado_em),
            col(UsuarioEntity.atualizado_em),
        )
        stmt = stmt.where(UsuarioEntity.id == usuario_id)

        result = await self._session.exec(stmt)
        row = result.one_or_none()

        if row is None:
            return None

        return IdentificacaoUsuario(
            id=row[0],
            nome=row[1],
            email=row[2],
            criado_em=row[3],
            atualizado_em=row[4],
        )
