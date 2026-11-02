from typing import Annotated

from fastapi import Depends

from aegir_hotel.http.errors import handles_exception
from aegir_hotel.http.routing import APIRouter
from aegir_hotel.modules.health.errors import DatabaseUnavailableError
from aegir_hotel.modules.health.schemas import HealthOk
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
    response_description="Aplicação saudável.",
    responses={200: {"content": {"application/json": {"example": {"status": "ok"}}}}},
)
@handles_exception(
    DatabaseUnavailableError,
    status_code=503,
    description="Banco de dados indisponível.",
)
async def health(service: Annotated[HealthService, Depends()]) -> HealthOk:
    await service.check_health()
    return HealthOk()
