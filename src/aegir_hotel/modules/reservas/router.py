from typing import Annotated
from uuid import UUID

from fastapi import Depends, Path, Query, Response
from fastapi.exceptions import RequestValidationError

from aegir_hotel.core.errors import InvalidInput
from aegir_hotel.http.dependencies import require_json
from aegir_hotel.http.errors import handles_exception
from aegir_hotel.http.routing import APIRouter
from aegir_hotel.modules.identidade.dependencies import SessaoAtiva, SessaoAtual
from aegir_hotel.modules.identidade.errors import NaoAutenticado
from aegir_hotel.modules.reservas.domain import Reserva
from aegir_hotel.modules.reservas.errors import (
    AcomodacaoIndisponivel,
    CapacidadeExcedida,
    PrazoCancelamentoEncerrado,
    ReservaNaoCancelavel,
    ReservaNaoEncontrada,
    TipoAcomodacaoNaoEncontrado,
)
from aegir_hotel.modules.reservas.examples import (
    DISPONIBILIDADE_EXAMPLE,
    RESERVA_EXAMPLE,
)
from aegir_hotel.modules.reservas.schemas import (
    ConsultaDisponibilidade,
    Disponibilidade,
    ReservasPage,
    SolicitacaoReserva,
)
from aegir_hotel.modules.reservas.service import ReservasService

TAGS = [
    {
        "name": "Reservas",
        "description": "Reservas de acomodações feitas pelos clientes.",
    },
]

router = APIRouter(prefix="/reservas", tags=[tag["name"] for tag in TAGS])


@router.get(
    "",
    summary="Listar reservas",
    description=(
        "Lista as reservas do cliente da sessão, de todos os status, da mais "
        "recente para a mais antiga, em páginas. `tamanho` vai de 1 a 50, com "
        "padrão 10. Para a página seguinte, envie em `cursor` o "
        "`proximo_cursor` da página atual; ele é nulo na última página. Valores "
        "em dinheiro são strings decimais com 2 casas."
    ),
    response_description="Página de reservas do cliente.",
    responses={
        200: {
            "content": {
                "application/json": {
                    "example": {
                        "itens": [RESERVA_EXAMPLE],
                        "proximo_cursor": RESERVA_EXAMPLE["id"],
                    }
                }
            }
        }
    },
)
async def listar_reservas(
    sessao: SessaoAtual,
    service: Annotated[ReservasService, Depends()],
    tamanho: Annotated[
        int, Query(ge=1, le=50, description="Quantidade de reservas por página.")
    ] = 10,
    cursor: Annotated[
        UUID | None,
        Query(
            description=(
                "`proximo_cursor` da página anterior; omita para a primeira página."
            )
        ),
    ] = None,
) -> ReservasPage:
    return await service.listar(sessao.usuario.id, tamanho=tamanho, cursor=cursor)


@router.get(
    "/disponibilidade",
    summary="Consultar disponibilidade",
    description=(
        "Lista as datas de check-in possíveis num tipo de acomodação, de "
        "`inicio` até o dia anterior a `fim`, e o check-out máximo de cada uma. "
        "Não exige sessão. Uma data aparece quando ao menos uma acomodação do tipo "
        "está livre naquela noite. O `check_out_maximo` é a data mais distante "
        "até a qual uma dessas acomodações fica livre e não passa de `fim`. A "
        "noite do check-out não conta: o check-out pode ser no dia do check-in de "
        "outra reserva. `inicio` é hoje ou depois, no fuso do hotel, e o período "
        "tem até 366 dias. A consulta não reserva a acomodação: se outra reserva "
        "for criada antes, `POST /api/reservas` responde 409."
    ),
    response_description="Datas de check-in possíveis e o check-out máximo de cada uma.",
    responses={
        200: {"content": {"application/json": {"example": DISPONIBILIDADE_EXAMPLE}}}
    },
)
@handles_exception(TipoAcomodacaoNaoEncontrado, status_code=404)
async def consultar_disponibilidade(
    consulta: Annotated[ConsultaDisponibilidade, Query()],
    service: Annotated[ReservasService, Depends()],
) -> Disponibilidade:
    return await service.consultar_disponibilidade(consulta)


@router.get(
    "/proxima",
    summary="Consultar próxima estadia",
    description=(
        "Devolve a próxima estadia do cliente da sessão: a reserva pendente ou "
        "confirmada com o check-in mais próximo, de hoje em diante, no fuso do "
        "hotel. Responde 204 sem corpo quando não há próxima estadia. Valores "
        "em dinheiro são strings decimais com 2 casas."
    ),
    response_model=Reserva,
    response_description="Próxima estadia do cliente.",
    responses={
        200: {"content": {"application/json": {"example": RESERVA_EXAMPLE}}},
        204: {"description": "O cliente não tem próxima estadia."},
    },
)
async def consultar_proxima_estadia(
    sessao: SessaoAtual,
    service: Annotated[ReservasService, Depends()],
) -> Reserva | Response:
    reserva = await service.proxima(sessao.usuario.id)
    if reserva is None:
        return Response(status_code=204)
    return reserva


@router.post(
    "/{reserva_id}/cancelar",
    summary="Cancelar reserva",
    description=(
        "Cancela uma reserva do cliente da sessão e libera o período da "
        "acomodação. Uma reserva pendente é cancelada a qualquer momento. Uma "
        "reserva confirmada é cancelada até o prazo de cancelamento, 72 horas "
        "antes do horário de check-in (15h da data de check-in, no fuso do "
        "hotel), com reembolso do valor total. Depois do prazo, a reserva "
        "confirmada não é cancelada. Reservas canceladas não são canceladas."
    ),
    response_description="Reserva cancelada.",
    responses={
        200: {
            "content": {
                "application/json": {
                    "example": RESERVA_EXAMPLE | {"status": "CANCELADA"}
                }
            }
        }
    },
)
@handles_exception(ReservaNaoEncontrada, status_code=404)
@handles_exception(ReservaNaoCancelavel, status_code=409)
@handles_exception(PrazoCancelamentoEncerrado, status_code=409)
@handles_exception(NaoAutenticado, status_code=401)
async def cancelar_reserva(
    reserva_id: Annotated[UUID, Path(description="Identificador da reserva.")],
    sessao: SessaoAtiva,
    service: Annotated[ReservasService, Depends()],
) -> Reserva:
    return await service.cancelar(sessao.usuario.id, reserva_id)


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
@handles_exception(NaoAutenticado, status_code=401)
async def solicitar_reserva(
    data: SolicitacaoReserva,
    sessao: SessaoAtiva,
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
