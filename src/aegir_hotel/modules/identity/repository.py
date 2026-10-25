from uuid import UUID

from pydantic import EmailStr
from sqlmodel import func, select
from sqlmodel.ext.asyncio.session import AsyncSession

from aegir_hotel.core.database import DatabaseSession
from aegir_hotel.modules.identity.domain import Usuario, UsuarioComCredenciais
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
    ) -> Usuario:
        usuario = UsuarioEntity(nome=nome, email=email, senha_hash=senha_hash)

        self._session.add(usuario)
        await self._session.flush()

        return Usuario.model_validate(usuario, from_attributes=True)

    async def buscar_credenciais(self, email: str) -> UsuarioComCredenciais | None:
        stmt = select(UsuarioEntity).where(func.lower(UsuarioEntity.email) == email)
        result = await self._session.exec(stmt)

        usuario = result.one_or_none()
        if usuario is None:
            return None
        return UsuarioComCredenciais(
            usuario=Usuario.model_validate(usuario, from_attributes=True),
            senha_hash=usuario.senha_hash,
        )

    async def identificar(self, usuario_id: UUID) -> Usuario | None:
        usuario = await self._session.get(UsuarioEntity, usuario_id)

        if usuario is None:
            return None
        return Usuario.model_validate(usuario, from_attributes=True)
