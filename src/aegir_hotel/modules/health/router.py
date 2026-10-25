from typing import Annotated

from fastapi import Depends, Response

from aegir_hotel.http.routing import APIRouter
from aegir_hotel.modules.health.schemas import HealthError, HealthResponse
from aegir_hotel.modules.health.service import HealthService

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    name="Verificar Saúde da Aplicação",
    description="Verifica se a aplicação está saudável.",
    response_model=HealthResponse,
    responses={
        503: {
            "model": HealthError,
        },
    },
)
async def health(
    response: Response,
    service: Annotated[HealthService, Depends()],
) -> HealthResponse:
    result = await service.check_health()

    if result.status == "error":
        response.status_code = 503
    return result
