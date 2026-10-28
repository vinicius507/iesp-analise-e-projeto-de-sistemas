from typing import Annotated

from fastapi import Depends, Response

from aegir_hotel.http.routing import APIRouter
from aegir_hotel.modules.health.schemas import HealthError, HealthResponse
from aegir_hotel.modules.health.service import HealthService

TAGS = [
    {
        "name": "Saúde",
        "description": "Disponibilidade da aplicação e de suas dependências.",
    },
]

router = APIRouter(tags=[tag["name"] for tag in TAGS])


@router.get(
    "/health",
    summary="Verificar saúde da aplicação",
    description=(
        "Verifica se a aplicação está saudável, inclusive o acesso ao banco de "
        "dados. Não verifica a versão do schema do banco."
    ),
    response_model=HealthResponse,
    response_description="Aplicação saudável.",
    responses={
        200: {"content": {"application/json": {"example": {"status": "ok"}}}},
        503: {
            "model": HealthError,
            "description": "Banco de dados indisponível.",
            "content": {
                "application/json": {
                    "example": {
                        "status": "error",
                        "message": "Não foi possível acessar o banco de dados.",
                    }
                }
            },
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
