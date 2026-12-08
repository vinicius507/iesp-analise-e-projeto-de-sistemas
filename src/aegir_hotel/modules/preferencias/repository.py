from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core import tables
from aegir_hotel.core.database import DatabaseSession
from aegir_hotel.modules.preferencias.domain import Preferencias

Valor = str | bool | None


class PreferenciasRepository:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    async def buscar(self, usuario_id: UUID) -> Preferencias:
        """The preferências of the usuário; all null when none was chosen."""

        stored = await self._session.scalar(
            select(tables.Preferencias).where(
                tables.Preferencias.usuario_id == usuario_id
            )
        )
        if stored is None:
            return Preferencias()
        return Preferencias.model_validate(stored, from_attributes=True)

    async def alterar(self, usuario_id: UUID, valores: dict[str, Valor]) -> None:
        """Write only the columns in `valores`, creating the row if needed (UPSERT)."""

        stmt = insert(tables.Preferencias).values(usuario_id=usuario_id, **valores)
        _ = await self._session.execute(
            stmt.on_conflict_do_update(
                index_elements=[tables.Preferencias.usuario_id],
                set_={**valores, "atualizado_em": func.now()},
            )
        )

    async def apagar(self, usuario_id: UUID) -> None:
        _ = await self._session.execute(
            delete(tables.Preferencias).where(
                tables.Preferencias.usuario_id == usuario_id
            )
        )
