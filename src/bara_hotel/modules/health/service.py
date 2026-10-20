from typing import Annotated

from fastapi import Depends

from bara_hotel.modules.health.errors import DatabaseUnavailableError
from bara_hotel.modules.health.repository import HealthRepository
from bara_hotel.modules.health.schemas import HealthError, HealthOk, HealthResponse


class HealthService:
    def __init__(
        self,
        repository: Annotated[HealthRepository, Depends(HealthRepository)],
    ) -> None:
        self._repository: HealthRepository = repository

    async def check_health(self) -> HealthResponse:
        try:
            await self._repository.check_database()
        except DatabaseUnavailableError:
            return HealthError(message="Não foi possível acessar o banco de dados.")
        return HealthOk()
