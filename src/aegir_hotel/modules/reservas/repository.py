from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import NamedTuple
from uuid import UUID

from sqlalchemy import func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core.database import DatabaseSession
from aegir_hotel.core.tables import Reservas
from aegir_hotel.modules.reservas.domain import (
    Reserva,
    StatusReserva,
    TipoAcomodacaoReservado,
)


class StoredReserva(NamedTuple):
    """A stored reserva, without the tipo de acomodação, which the catálogo owns."""

    id: UUID
    status: StatusReserva
    data_check_in: date
    data_check_out: date
    quantidade_hospedes: int
    diaria_contratada: Decimal
    acomodacao_id: UUID


class ReservasRepository:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    async def listar_acomodacoes_ocupadas(
        self,
        acomodacao_ids: Sequence[UUID],
        *,
        data_check_in: date,
        data_check_out: date,
    ) -> set[UUID]:
        """Acomodações with a reserva not cancelled that crosses [check-in, check-out)."""

        stmt = (
            select(Reservas.acomodacao_id)
            .where(
                Reservas.acomodacao_id.in_(acomodacao_ids),
                Reservas.status != StatusReserva.CANCELADA,
                Reservas.data_check_in < data_check_out,
                Reservas.data_check_out > data_check_in,
            )
            .distinct()
        )
        return set(await self._session.scalars(stmt))

    async def criar(
        self,
        *,
        cliente_id: UUID,
        acomodacao_id: UUID,
        tipo_acomodacao: TipoAcomodacaoReservado,
        data_check_in: date,
        data_check_out: date,
        quantidade_hospedes: int,
        diaria_contratada: Decimal,
    ) -> Reserva:
        stmt = (
            insert(Reservas)
            .values(
                cliente_id=cliente_id,
                acomodacao_id=acomodacao_id,
                data_check_in=data_check_in,
                data_check_out=data_check_out,
                quantidade_hospedes=quantidade_hospedes,
                diaria_contratada=diaria_contratada,
                status=StatusReserva.PENDENTE,
            )
            .returning(Reservas.id, Reservas.status)
        )
        reserva_id, status = (await self._session.execute(stmt)).one()
        return Reserva(
            id=reserva_id,
            status=StatusReserva(status),
            data_check_in=data_check_in,
            data_check_out=data_check_out,
            quantidade_hospedes=quantidade_hospedes,
            diaria_contratada=diaria_contratada,
            tipo_acomodacao=tipo_acomodacao,
        )

    async def listar_por_cliente(
        self, cliente_id: UUID, *, before: UUID | None, limit: int
    ) -> list[StoredReserva]:
        """The cliente's reservas, newest first, with id below `before` if given."""

        stmt = (
            select(
                Reservas.id,
                Reservas.status,
                Reservas.data_check_in,
                Reservas.data_check_out,
                Reservas.quantidade_hospedes,
                Reservas.diaria_contratada,
                Reservas.acomodacao_id,
            )
            .where(Reservas.cliente_id == cliente_id)
            .order_by(Reservas.id.desc())
            .limit(limit)
        )
        if before is not None:
            stmt = stmt.where(Reservas.id < before)
        rows = await self._session.execute(stmt)
        return [
            StoredReserva(
                id=reserva_id,
                status=StatusReserva(status),
                data_check_in=check_in,
                data_check_out=check_out,
                quantidade_hospedes=hospedes,
                diaria_contratada=diaria,
                acomodacao_id=acomodacao_id,
            )
            for (
                reserva_id,
                status,
                check_in,
                check_out,
                hospedes,
                diaria,
                acomodacao_id,
            ) in rows
        ]

    async def buscar_do_cliente(
        self, reserva_id: UUID, cliente_id: UUID
    ) -> StoredReserva | None:
        """The cliente's reserva, locked until the end of the transaction."""

        stmt = (
            select(
                Reservas.id,
                Reservas.status,
                Reservas.data_check_in,
                Reservas.data_check_out,
                Reservas.quantidade_hospedes,
                Reservas.diaria_contratada,
                Reservas.acomodacao_id,
            )
            .where(Reservas.id == reserva_id, Reservas.cliente_id == cliente_id)
            .with_for_update()
        )
        row = (await self._session.execute(stmt)).one_or_none()
        if row is None:
            return None
        (
            found_id,
            status,
            check_in,
            check_out,
            hospedes,
            diaria,
            acomodacao_id,
        ) = row
        return StoredReserva(
            id=found_id,
            status=StatusReserva(status),
            data_check_in=check_in,
            data_check_out=check_out,
            quantidade_hospedes=hospedes,
            diaria_contratada=diaria,
            acomodacao_id=acomodacao_id,
        )

    async def alterar_status(self, reserva_id: UUID, status: StatusReserva) -> None:
        stmt = (
            update(Reservas)
            .where(Reservas.id == reserva_id)
            .values(status=status, atualizado_em=func.now())
        )
        _ = await self._session.execute(stmt)
