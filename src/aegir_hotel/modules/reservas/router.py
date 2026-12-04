from typing import Annotated

from fastapi import Depends
from fastapi.exceptions import RequestValidationError

from aegir_hotel.core.errors import InvalidInput
from aegir_hotel.http.dependencies import require_json
from aegir_hotel.http.errors import handles_exception
from aegir_hotel.http.routing import APIRouter
from aegir_hotel.modules.identidade.dependencies import SessaoCliente
from aegir_hotel.modules.reservas.domain import Reserva
from aegir_hotel.modules.reservas.errors import (
    AcomodacaoIndisponivel,
    CapacidadeExcedida,
    TipoAcomodacaoNaoEncontrado,
)
from aegir_hotel.modules.reservas.schemas import SolicitacaoReserva
from aegir_hotel.modules.reservas.service import ReservasService

RESERVA_EXAMPLE = {
    "id": "0199a3c4-5e6f-7a8b-9c0d-1e2f3a4b5c6d",
    "status": "PENDENTE",
    "data_check_in": "2026-12-20",
    "data_check_out": "2026-12-24",
    "quantidade_hospedes": 2,
    "diaria_contratada": "8700.00",
    "valor_total": "34800.00",
    "tipo_acomodacao": {
        "codigo": "suite-falesia",
        "nome": "Suíte Falésia",
        "foto_url": "/photos/suite-cliff.webp",
    },
}

TAGS = [
    {
        "name": "Reservas",
        "description": "Reservas de acomodações feitas pelos clientes.",
    },
]

router = APIRouter(prefix="/reservas", tags=[tag["name"] for tag in TAGS])


@router.post(
    "",
    summary="Solicitar reserva",
    description=(
        "Cria uma reserva pendente para o cliente da sessão. O cliente escolhe o "
        "tipo de acomodação pelo código, as datas e a quantidade de hóspedes; o "
        "sistema escolhe uma acomodação livre do tipo no período e contrata a "
        "diária de catálogo. O check-in é hoje ou depois, no fuso do hotel, e o "
        "check-out não conta como noite: uma reserva pode começar no dia em que "
        "outra termina. A quantidade de hóspedes acima da capacidade do tipo "
        "responde 422 em `quantidade_hospedes`. Valores em dinheiro são strings "
        "decimais com 2 casas."
    ),
    status_code=201,
    response_description="Reserva pendente criada.",
    responses={201: {"content": {"application/json": {"example": RESERVA_EXAMPLE}}}},
    dependencies=[Depends(require_json)],
)
@handles_exception(TipoAcomodacaoNaoEncontrado, status_code=404)
@handles_exception(AcomodacaoIndisponivel, status_code=409)
async def solicitar_reserva(
    data: SolicitacaoReserva,
    sessao: SessaoCliente,
    service: Annotated[ReservasService, Depends()],
) -> Reserva:
    try:
        return await service.solicitar(sessao.usuario.id, data)
    except CapacidadeExcedida as exc:
        failure = InvalidInput("capacidade_excedida", str(exc))
        raise RequestValidationError(
            [
                {
                    "loc": ("body", "quantidade_hospedes"),
                    "type": "value_error",
                    "msg": str(failure),
                    "ctx": {"error": failure},
                }
            ]
        ) from exc
