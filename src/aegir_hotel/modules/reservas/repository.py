from collections.abc import Sequence
from datetime import date, datetime
from decimal import Decimal
from typing import NamedTuple
from uuid import UUID

from sqlalchemy import Row, and_, func, insert, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core.database import DatabaseSession
from aegir_hotel.core.tables import Reservas
from aegir_hotel.modules.reservas.domain import (
    OccupiedPeriod,
    Reserva,
    StatusReserva,
    TipoAcomodacaoReservado,
    today,
    valor_total,
)

# Status of a reserva that is still an upcoming stay.
PROXIMAS = (StatusReserva.PENDENTE, StatusReserva.CONFIRMADA)


class StoredReserva(NamedTuple):
    """A stored reserva, without the tipo de acomodação, which the catálogo owns."""

    id: UUID
    status: StatusReserva
    data_check_in: date
    data_check_out: date
    quantidade_hospedes: int
    diaria_contratada: Decimal
    acomodacao_id: UUID
    cliente_id: UUID

    @property
    def valor_total(self) -> Decimal:
        return valor_total(
            self.diaria_contratada, self.data_check_in, self.data_check_out
        )


class ReservaPendente(NamedTuple):
    """Pending reserva fields needed to evaluate its prazo de expiração."""

    id: UUID
    criado_em: datetime
    data_check_in: date


def select_stored():
    """The columns of a `StoredReserva`, in the order of its fields."""

    return select(
        Reservas.id,
        Reservas.status,
        Reservas.data_check_in,
        Reservas.data_check_out,
        Reservas.quantidade_hospedes,
        Reservas.diaria_contratada,
        Reservas.acomodacao_id,
        Reservas.cliente_id,
    )


def to_stored(
    row: Row[UUID, str, date, date, int, Decimal, UUID, UUID],
) -> StoredReserva:
    (
        reserva_id,
        status,
        check_in,
        check_out,
        hospedes,
        diaria,
        acomodacao_id,
        cliente_id,
    ) = row

    return StoredReserva(
        id=reserva_id,
        status=StatusReserva(status),
        data_check_in=check_in,
        data_check_out=check_out,
        quantidade_hospedes=hospedes,
        diaria_contratada=diaria,
        acomodacao_id=acomodacao_id,
        cliente_id=cliente_id,
    )


def occupies(acomodacao_ids: Sequence[UUID], *, inicio: date, fim: date):
    """Conditions of a reserva not cancelled that crosses [inicio, fim) in the acomodações."""

    return (
        Reservas.acomodacao_id.in_(acomodacao_ids),
        Reservas.status != StatusReserva.CANCELADA,
        Reservas.data_check_in < fim,
        Reservas.data_check_out > inicio,
    )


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
            .where(*occupies(acomodacao_ids, inicio=data_check_in, fim=data_check_out))
            .distinct()
        )
        return set(await self._session.scalars(stmt))

    async def listar_periodos_ocupados(
        self, acomodacao_ids: Sequence[UUID], *, inicio: date, fim: date
    ) -> list[OccupiedPeriod]:
        """Periods of the reservas not cancelled that cross [inicio, fim)."""

        stmt = select(
            Reservas.acomodacao_id, Reservas.data_check_in, Reservas.data_check_out
        ).where(*occupies(acomodacao_ids, inicio=inicio, fim=fim))

        rows = await self._session.execute(stmt)
        periodos: list[OccupiedPeriod] = []
        for row in rows:
            acomodacao_id, check_in, check_out = row
            periodos.append(OccupiedPeriod(acomodacao_id, check_in, check_out))
        return periodos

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
            select_stored()
            .where(Reservas.cliente_id == cliente_id)
            .order_by(Reservas.id.desc())
            .limit(limit)
        )
        if before is not None:
            stmt = stmt.where(Reservas.id < before)

        rows = await self._session.execute(stmt)
        return [to_stored(row) for row in rows]

    async def buscar_proxima(self, cliente_id: UUID) -> StoredReserva | None:
        """The cliente's next stay: pending or confirmed, check-in from today on."""

        stmt = (
            select_stored()
            .where(
                Reservas.cliente_id == cliente_id,
                Reservas.status.in_(PROXIMAS),
                Reservas.data_check_in >= today(),
            )
            .order_by(Reservas.data_check_in, Reservas.id)
            .limit(1)
        )

        row = (await self._session.execute(stmt)).one_or_none()
        return None if row is None else to_stored(row)

    async def buscar_do_cliente(
        self, reserva_id: UUID, cliente_id: UUID
    ) -> StoredReserva | None:
        """The cliente's reserva, locked until the end of the transaction."""

        stmt = (
            select_stored()
            .where(Reservas.id == reserva_id, Reservas.cliente_id == cliente_id)
            .with_for_update()
        )

        row = (await self._session.execute(stmt)).one_or_none()
        return None if row is None else to_stored(row)

    async def buscar_para_atualizar(self, reserva_id: UUID) -> StoredReserva | None:
        """Any cliente's reserva, locked until the end of the transaction."""

        stmt = select_stored().where(Reservas.id == reserva_id).with_for_update()

        row = (await self._session.execute(stmt)).one_or_none()
        return None if row is None else to_stored(row)

    async def travar_para_exclusao(self, cliente_id: UUID) -> list[StoredReserva]:
        """
        The cliente's pending reservas and the confirmed ones from today on,
        locked in id order until the end of the transaction.

        A reserva confirmed while the lock waits is read again, with the new
        status, so the exclusão de conta sees it.
        """

        stmt = (
            select_stored()
            .where(
                Reservas.cliente_id == cliente_id,
                or_(
                    Reservas.status == StatusReserva.PENDENTE,
                    and_(
                        Reservas.status == StatusReserva.CONFIRMADA,
                        Reservas.data_check_in >= today(),
                    ),
                ),
            )
            .order_by(Reservas.id)
            .with_for_update()
        )

        rows = await self._session.execute(stmt)
        return [to_stored(row) for row in rows]

    async def alterar_status(self, reserva_id: UUID, status: StatusReserva) -> None:
        stmt = (
            update(Reservas)
            .where(Reservas.id == reserva_id)
            .values(status=status, atualizado_em=func.now())
        )
        _ = await self._session.execute(stmt)

    async def listar_pendentes_para_expirar(
        self, criadas_ate: datetime
    ) -> list[ReservaPendente]:
        """
        Pending reservas created at or before `criadas_ate`, locked until the
        end of the transaction, skipping rows locked by another transaction.
        """

        stmt = (
            select(Reservas.id, Reservas.criado_em, Reservas.data_check_in)
            .where(
                Reservas.status == StatusReserva.PENDENTE,
                Reservas.criado_em <= criadas_ate,
            )
            .order_by(Reservas.id)
            .with_for_update(skip_locked=True)
        )
        rows = await self._session.execute(stmt)
        pendentes: list[ReservaPendente] = []
        for row in rows:
            reserva_id, criado_em, data_check_in = row
            pendentes.append(ReservaPendente(reserva_id, criado_em, data_check_in))
        return pendentes
