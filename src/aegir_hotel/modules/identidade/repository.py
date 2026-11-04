from uuid import UUID

from pydantic import EmailStr
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core.database import DatabaseSession
from aegir_hotel.core.tables import Usuarios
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
        return UsuarioComCredenciais(
            usuario=Usuario.model_validate(usuario, from_attributes=True),
            senha_hash=usuario.senha_hash,
        )

    async def identificar(self, usuario_id: UUID) -> Usuario | None:
        usuario = await self._session.get(Usuarios, usuario_id)

        if usuario is None:
            return None
        return Usuario.model_validate(usuario, from_attributes=True)
