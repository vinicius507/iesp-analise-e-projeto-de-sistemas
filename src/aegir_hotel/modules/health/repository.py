import asyncio

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core.config import AppSettings
from aegir_hotel.core.database import DatabaseSession
from aegir_hotel.modules.health.errors import DatabaseUnavailableError


class HealthRepository:
    def __init__(self, session: DatabaseSession, settings: AppSettings) -> None:
        self._session: AsyncSession = session
        self._timeout: float = settings.health_timeout_seconds

    async def check_database(self) -> None:
        try:
            async with asyncio.timeout(self._timeout):
                _ = await self._session.execute(text("SELECT 1"))
        except (SQLAlchemyError, TimeoutError, OSError) as exc:
            raise DatabaseUnavailableError(
                "Não foi possível acessar o banco de dados."
            ) from exc
