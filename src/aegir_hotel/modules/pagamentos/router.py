from typing import Annotated
from uuid import UUID

from fastapi import Depends, Path

from aegir_hotel.http.dependencies import require_json
from aegir_hotel.http.errors import handles_exception
from aegir_hotel.http.routing import APIRouter
from aegir_hotel.modules.identidade.dependencies import SessaoAtual
from aegir_hotel.modules.pagamentos.domain import PagamentoPix
from aegir_hotel.modules.pagamentos.errors import (
    PagamentoPixExpirado,
    PagamentoPixNaoEncontrado,
    PagamentoPixNaoPendente,
)
from aegir_hotel.modules.pagamentos.schemas import ConfirmacaoPix
from aegir_hotel.modules.reservas.domain import Reserva
from aegir_hotel.modules.reservas.errors import ReservaNaoEncontrada, ReservaNaoPendente
from aegir_hotel.modules.reservas.router import RESERVA_EXAMPLE
from aegir_hotel.modules.reservas.service import ReservasService

PAGAMENTO_PIX_EXAMPLE = {
    "link": "https://aegir.example/pix?token=1rT8c2mY6Qp0vX3kLwZ9bN4dF7hJ5sA2gE8uI0oP1qW",
    "qr_code": "data:image/svg+xml;charset=utf-8,%3Csvg%20xmlns%3D%22...%22%3E",
    "valor": "34800.00",
    "expira_em": "2026-12-05T18:30:00Z",
}

TAGS = [
    {
        "name": "Pagamentos",
        "description": "Pagamento PIX simulado das reservas.",
    },
]

router = APIRouter(tags=[tag["name"] for tag in TAGS])


@router.post(
    "/reservas/{reserva_id}/pix",
    summary="Gerar pagamento PIX",
    description=(
        "Gera o pagamento PIX simulado de uma reserva pendente do usuário da "
        "sessão: o link da página de confirmação, o QR code do link e o valor "
        "total. O token do link vale 30 minutos; enquanto vale, gerar de novo "
        "devolve o mesmo link. Depois disso, gerar cria um link novo, e o antigo "
        "deixa de valer. Valores em dinheiro são strings decimais com 2 casas."
    ),
    response_description="Pagamento PIX da reserva.",
    responses={
        200: {"content": {"application/json": {"example": PAGAMENTO_PIX_EXAMPLE}}}
    },
)
@handles_exception(
    ReservaNaoEncontrada,
    status_code=404,
    description="Reserva não encontrada entre as do usuário da sessão.",
)
@handles_exception(ReservaNaoPendente, status_code=409)
async def gerar_pagamento_pix(
    reserva_id: Annotated[UUID, Path(description="Identificador da reserva.")],
    sessao: SessaoAtual,
    service: Annotated[ReservasService, Depends()],
) -> PagamentoPix:
    return await service.gerar_pix(sessao.usuario.id, reserva_id)


@router.post(
    "/pagamentos/pix/confirmar",
    summary="Confirmar pagamento PIX",
    description=(
        "Confirma o pagamento PIX simulado pelo token do link e confirma a "
        "reserva. A rota não exige sessão: o token do link é a credencial. O "
        "token vale 30 minutos e uma só confirmação; um token vencido, ou "
        "substituído por um PIX novo, responde 409 e pede um novo QR code."
    ),
    response_description="Reserva confirmada.",
    responses={
        200: {
            "content": {
                "application/json": {
                    "example": RESERVA_EXAMPLE | {"status": "CONFIRMADA"}
                }
            }
        }
    },
    dependencies=[Depends(require_json)],
)
@handles_exception(PagamentoPixNaoEncontrado, status_code=404)
@handles_exception(ReservaNaoPendente, status_code=409)
@handles_exception(PagamentoPixNaoPendente, status_code=409)
@handles_exception(PagamentoPixExpirado, status_code=409)
async def confirmar_pagamento_pix(
    data: ConfirmacaoPix,
    service: Annotated[ReservasService, Depends()],
) -> Reserva:
    return await service.confirmar_pelo_pagamento(data.token.get_secret_value())
