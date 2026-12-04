from typing import Annotated
from uuid import UUID

from fastapi import Depends
from psycopg.errors import ExclusionViolation
from sqlalchemy.exc import IntegrityError

from aegir_hotel.core.transactions import TransactionService
from aegir_hotel.modules.catalogo.domain import TipoAcomodacao
from aegir_hotel.modules.catalogo.service import CatalogoService
from aegir_hotel.modules.reservas.domain import Reserva, TipoAcomodacaoReservado
from aegir_hotel.modules.reservas.errors import (
    AcomodacaoIndisponivel,
    CapacidadeExcedida,
    TipoAcomodacaoNaoEncontrado,
)
from aegir_hotel.modules.reservas.repository import ReservasRepository
from aegir_hotel.modules.reservas.schemas import ReservasPage, SolicitacaoReserva

PERIODO_CONSTRAINT = "ex_reservas_periodo_acomodacao"


def is_periodo_conflict(exc: IntegrityError) -> bool:
    """Another reserva for the same acomodação and period was stored meanwhile."""

    return (
        isinstance(exc.orig, ExclusionViolation)
        and exc.orig.diag.constraint_name == PERIODO_CONSTRAINT
    )


def reservado(tipo: TipoAcomodacao) -> TipoAcomodacaoReservado:
    """The summary of the tipo that a reserva exposes (ADR 0022)."""

    return TipoAcomodacaoReservado(
        codigo=tipo.codigo, nome=tipo.nome, foto_url=tipo.foto_url
    )


class ReservasService:
    def __init__(
        self,
        repository: Annotated[ReservasRepository, Depends()],
        catalogo: Annotated[CatalogoService, Depends()],
        transactions: Annotated[TransactionService, Depends()],
    ) -> None:
        self._repository: ReservasRepository = repository
        self._catalogo: CatalogoService = catalogo
        self._transactions: TransactionService = transactions

    async def solicitar(self, cliente_id: UUID, data: SolicitacaoReserva) -> Reserva:
        """Create a pending reserva in a free acomodação of the requested tipo."""

        try:
            async with self._transactions.begin(ator=cliente_id):
                return await self._criar(cliente_id, data)
        except IntegrityError as exc:
            if is_periodo_conflict(exc):
                raise AcomodacaoIndisponivel from exc
            raise

    async def listar(
        self, cliente_id: UUID, *, tamanho: int, cursor: UUID | None
    ) -> ReservasPage:
        """A page of the cliente's reservas, newest first, of every status."""

        # One more than the page, to know whether another page follows.
        gravadas = await self._repository.listar_por_cliente(
            cliente_id, antes_de=cursor, limite=tamanho + 1
        )
        pagina = gravadas[:tamanho]
        tipos = await self._catalogo.buscar_tipos_das_acomodacoes(
            [gravada.acomodacao_id for gravada in pagina]
        )
        itens = [
            Reserva(
                id=gravada.id,
                status=gravada.status,
                data_check_in=gravada.data_check_in,
                data_check_out=gravada.data_check_out,
                quantidade_hospedes=gravada.quantidade_hospedes,
                diaria_contratada=gravada.diaria_contratada,
                tipo_acomodacao=reservado(tipos[gravada.acomodacao_id]),
            )
            for gravada in pagina
        ]
        proximo_cursor = pagina[-1].id if len(gravadas) > tamanho else None
        return ReservasPage(itens=itens, proximo_cursor=proximo_cursor)

    async def _criar(self, cliente_id: UUID, data: SolicitacaoReserva) -> Reserva:
        tipo = await self._catalogo.buscar_tipo(data.codigo)

        if tipo is None:
            raise TipoAcomodacaoNaoEncontrado

        if data.quantidade_hospedes > tipo.capacidade:
            raise CapacidadeExcedida

        acomodacoes = await self._catalogo.listar_acomodacoes(tipo.id)
        ocupadas = await self._repository.listar_acomodacoes_ocupadas(
            [acomodacao.id for acomodacao in acomodacoes],
            data_check_in=data.data_check_in,
            data_check_out=data.data_check_out,
        )
        livre = next((a for a in acomodacoes if a.id not in ocupadas), None)

        if livre is None:
            raise AcomodacaoIndisponivel
        return await self._repository.criar(
            cliente_id=cliente_id,
            acomodacao_id=livre.id,
            tipo_acomodacao=reservado(tipo),
            data_check_in=data.data_check_in,
            data_check_out=data.data_check_out,
            quantidade_hospedes=data.quantidade_hospedes,
            diaria_contratada=tipo.diaria_catalogo,
        )
