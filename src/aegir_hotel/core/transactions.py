from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Literal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core.database import DatabaseSession


class TransactionService:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    @asynccontextmanager
    async def begin(
        self,
        *,
        ator: UUID | Literal["sistema"] | None = None,
    ) -> AsyncGenerator[None]:
        async with self._session.begin():
            if ator is not None:
                _ = await self._session.execute(
                    select(func.set_config("app.ator", str(ator), True))
                )
            yield
