from datetime import datetime, timedelta
from decimal import Decimal
from typing import NamedTuple
from uuid import UUID

from pydantic import SecretStr
from sqlalchemy import Row, func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core.database import DatabaseSession
from aegir_hotel.core.tables import Cobrancas, PagamentosPix
from aegir_hotel.modules.pagamentos.domain import StatusCobranca, StatusPagamentoPix


class StoredCobranca(NamedTuple):
    id: UUID
    valor: Decimal


class StoredPagamentoPix(NamedTuple):
    id: UUID
    cobranca_id: UUID
    status: StatusPagamentoPix
    codigo: str
    expira_em: datetime
    expirado: bool


def select_pix():
    """
    The columns of a `StoredPagamentoPix`, in the order of its fields. The
    expiry is compared with the clock of the database, which also writes it.
    """

    return select(
        PagamentosPix.id,
        PagamentosPix.cobranca_id,
        PagamentosPix.status,
        PagamentosPix.codigo,
        PagamentosPix.expira_em,
        (PagamentosPix.expira_em <= func.now()).label("expirado"),
    )


class CobrancasRepository:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    async def buscar_da_reserva(self, reserva_id: UUID) -> StoredCobranca | None:
        """The cobrança of the reserva, locked until the end of the transaction."""

        stmt = (
            select(Cobrancas.id, Cobrancas.valor)
            .where(Cobrancas.reserva_id == reserva_id)
            .with_for_update()
        )
        row = (await self._session.execute(stmt)).one_or_none()
        if row is None:
            return None
        cobranca_id, valor = row
        return StoredCobranca(id=cobranca_id, valor=valor)

    async def criar(self, reserva_id: UUID, valor: Decimal) -> StoredCobranca:
        stmt = (
            insert(Cobrancas)
            .values(
                reserva_id=reserva_id, valor=valor, status=StatusCobranca.AGUARDANDO
            )
            .returning(Cobrancas.id)
        )
        cobranca_id = (await self._session.scalars(stmt)).one()
        return StoredCobranca(id=cobranca_id, valor=valor)

    async def marcar_paga(self, cobranca_id: UUID) -> None:
        stmt = (
            update(Cobrancas)
            .where(Cobrancas.id == cobranca_id)
            .values(
                status=StatusCobranca.PAGA,
                paga_em=func.now(),
                atualizado_em=func.now(),
            )
        )
        _ = await self._session.execute(stmt)

    async def cancelar_aguardando(self, reserva_id: UUID) -> UUID | None:
        """Cancel the awaiting cobrança of the reserva; return its id, if any."""

        stmt = (
            update(Cobrancas)
            .where(
                Cobrancas.reserva_id == reserva_id,
                Cobrancas.status == StatusCobranca.AGUARDANDO,
            )
            .values(status=StatusCobranca.CANCELADA, atualizado_em=func.now())
            .returning(Cobrancas.id)
        )
        return (await self._session.scalars(stmt)).one_or_none()

    async def reembolsar_paga(self, reserva_id: UUID) -> None:
        """Refund the paid cobrança of the reserva, if any."""

        stmt = (
            update(Cobrancas)
            .where(
                Cobrancas.reserva_id == reserva_id,
                Cobrancas.status == StatusCobranca.PAGA,
            )
            .values(
                status=StatusCobranca.REEMBOLSADA,
                reembolsada_em=func.now(),
                atualizado_em=func.now(),
            )
        )
        _ = await self._session.execute(stmt)


class PagamentosPixRepository:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    async def buscar_pendente(self, cobranca_id: UUID) -> StoredPagamentoPix | None:
        """The pending PIX of the cobrança, at most one by a unique index."""

        stmt = select_pix().where(
            PagamentosPix.cobranca_id == cobranca_id,
            PagamentosPix.status == StatusPagamentoPix.PENDENTE,
        )
        row = (await self._session.execute(stmt)).one_or_none()
        return None if row is None else to_stored(row)

    async def buscar_reserva_do_txid(self, txid: SecretStr) -> UUID | None:
        stmt = (
            select(Cobrancas.reserva_id)
            .join(PagamentosPix, PagamentosPix.cobranca_id == Cobrancas.id)
            .where(PagamentosPix.txid == txid.get_secret_value())
        )
        return (await self._session.scalars(stmt)).one_or_none()

    async def buscar_por_txid(self, txid: SecretStr) -> StoredPagamentoPix | None:
        """The PIX of the txid, locked until the end of the transaction."""

        stmt = (
            select_pix()
            .where(PagamentosPix.txid == txid.get_secret_value())
            .with_for_update()
        )
        row = (await self._session.execute(stmt)).one_or_none()
        return None if row is None else to_stored(row)

    async def criar(
        self, *, cobranca_id: UUID, txid: str, codigo: str, validade: timedelta
    ) -> datetime:
        """Create a pending PIX that expires after `validade`; return its expiry."""

        stmt = (
            insert(PagamentosPix)
            .values(
                cobranca_id=cobranca_id,
                txid=txid,
                codigo=codigo,
                expira_em=func.now() + validade,
                status=StatusPagamentoPix.PENDENTE,
            )
            .returning(PagamentosPix.expira_em)
        )
        return (await self._session.scalars(stmt)).one()

    async def marcar_expirado(self, pix_id: UUID) -> None:
        stmt = (
            update(PagamentosPix)
            .where(PagamentosPix.id == pix_id)
            .values(status=StatusPagamentoPix.EXPIRADO, atualizado_em=func.now())
        )
        _ = await self._session.execute(stmt)

    async def cancelar_pendente(self, cobranca_id: UUID) -> None:
        stmt = (
            update(PagamentosPix)
            .where(
                PagamentosPix.cobranca_id == cobranca_id,
                PagamentosPix.status == StatusPagamentoPix.PENDENTE,
            )
            .values(status=StatusPagamentoPix.CANCELADO, atualizado_em=func.now())
        )
        _ = await self._session.execute(stmt)

    async def confirmar(self, pix_id: UUID, end_to_end_id: str) -> None:
        stmt = (
            update(PagamentosPix)
            .where(PagamentosPix.id == pix_id)
            .values(
                status=StatusPagamentoPix.CONFIRMADO,
                confirmado_em=func.now(),
                end_to_end_id=end_to_end_id,
                atualizado_em=func.now(),
            )
        )
        _ = await self._session.execute(stmt)


def to_stored(
    row: Row[UUID, UUID, str, str, datetime, bool],
) -> StoredPagamentoPix:
    pix_id, cobranca_id, status, codigo, expira_em, expirado = row
    return StoredPagamentoPix(
        id=pix_id,
        cobranca_id=cobranca_id,
        status=StatusPagamentoPix(status),
        codigo=codigo,
        expira_em=expira_em,
        expirado=expirado,
    )
