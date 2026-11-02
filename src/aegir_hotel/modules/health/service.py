from typing import Annotated

from fastapi import Depends

from aegir_hotel.modules.health.repository import HealthRepository


class HealthService:
    def __init__(
        self,
        repository: Annotated[HealthRepository, Depends()],
    ) -> None:
        self._repository: HealthRepository = repository

    async def check_health(self) -> None:
        await self._repository.check_database()
