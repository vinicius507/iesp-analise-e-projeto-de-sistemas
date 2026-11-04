from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from sqlalchemy import insert, select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core.config import Settings
from aegir_hotel.core.database import create_engine
from aegir_hotel.core.tables import (
    Acomodacoes,
    EventosAuditoria,
    EventosAuditoriaReserva,
    Reservas,
    TiposAcomodacao,
    Usuarios,
)
from aegir_hotel.core.transactions import (
    TransactionService,
    UniqueConstraintViolationError,
)


class Rollback(Exception):
    """Raised at the end of a test transaction so that it leaves no rows behind."""


async def create_reserva(session: AsyncSession, cliente_id: UUID) -> UUID:
    await session.execute(
        insert(Usuarios).values(
            id=cliente_id, nome="Cliente", email="c@example.com", senha_hash="hash"
        )
    )
    tipo_id = await session.scalar(
        insert(TiposAcomodacao)
        .values(
            nome="Suíte",
            descricao="Suíte de casal.",
            capacidade=2,
            diaria_catalogo=Decimal("300.00"),
        )
        .returning(TiposAcomodacao.id)
    )
    acomodacao_id = await session.scalar(
        insert(Acomodacoes)
        .values(numero="101", tipo_acomodacao_id=tipo_id)
        .returning(Acomodacoes.id)
    )
    reserva_id = await session.scalar(
        insert(Reservas)
        .values(
            cliente_id=cliente_id,
            acomodacao_id=acomodacao_id,
            data_check_in=date(2027, 1, 10),
            data_check_out=date(2027, 1, 12),
            diaria_contratada=Decimal("300.00"),
        )
        .returning(Reservas.id)
    )
    assert reserva_id is not None
    return reserva_id


@pytest.mark.parametrize("sistema", [False, True])
async def test_transaction_records_the_ator_in_the_reserva_evento(settings, sistema):
    cliente_id = uuid4()
    engine = create_engine(settings)
    try:
        async with AsyncSession(engine) as session:
            transactions = TransactionService(session)
            with pytest.raises(Rollback):
                async with transactions.begin(
                    ator="sistema" if sistema else cliente_id
                ):
                    reserva_id = await create_reserva(session, cliente_id)
                    eventos = await session.scalars(
                        select(EventosAuditoria.ator_usuario_id)
                        .join(
                            EventosAuditoriaReserva,
                            EventosAuditoriaReserva.evento_auditoria_id
                            == EventosAuditoria.id,
                        )
                        .where(EventosAuditoriaReserva.reserva_id == reserva_id)
                    )
                    assert eventos.all() == [None if sistema else cliente_id]
                    raise Rollback
    finally:
        await engine.dispose()


async def test_ator_does_not_reach_the_next_transaction(settings):
    cliente_id = uuid4()
    engine = create_engine(settings)
    try:
        async with AsyncSession(engine) as session:
            transactions = TransactionService(session)
            async with transactions.begin(ator=cliente_id):
                pass

            with pytest.raises(DBAPIError, match="requires app.ator"):
                async with transactions.begin():
                    await create_reserva(session, cliente_id)
    finally:
        await engine.dispose()


@pytest.mark.parametrize("failure", [None, "body", "commit", "other_constraint"])
async def test_transaction_commits_or_rolls_back_and_allows_session_reuse(
    database_url, failure
):
    engine = create_engine(Settings(database_url=database_url, _env_file=None))
    try:
        async with AsyncSession(engine) as session:
            transactions = TransactionService(session)
            async with transactions.begin():
                connection = await session.connection()
                await connection.exec_driver_sql(
                    "CREATE TEMP TABLE transaction_probe ("
                    "value integer NOT NULL, "
                    "CONSTRAINT uq_transaction_probe UNIQUE (value) "
                    "DEFERRABLE INITIALLY DEFERRED)"
                )

            async def write():
                async with transactions.begin():
                    connection = await session.connection()
                    await connection.exec_driver_sql(
                        "INSERT INTO transaction_probe VALUES (1)"
                    )
                    if failure == "body":
                        raise ValueError("Use case failure.")
                    if failure == "commit":
                        # The deferred constraint only fails when the transaction commits.
                        await connection.exec_driver_sql(
                            "INSERT INTO transaction_probe VALUES (1)"
                        )
                    if failure == "other_constraint":
                        await connection.exec_driver_sql(
                            "INSERT INTO transaction_probe VALUES (NULL)"
                        )

            if failure == "commit":
                with pytest.raises(UniqueConstraintViolationError) as exc:
                    await write()
                assert exc.value.constraint == "uq_transaction_probe"
                assert isinstance(exc.value.__cause__, IntegrityError)
            elif failure == "body":
                with pytest.raises(ValueError, match="Use case failure"):
                    await write()
            elif failure == "other_constraint":
                with pytest.raises(IntegrityError):
                    await write()
            else:
                await write()

            async with transactions.begin():
                connection = await session.connection()
                result = await connection.exec_driver_sql(
                    "SELECT value FROM transaction_probe"
                )
                assert result.scalars().all() == ([1] if failure is None else [])
                await connection.exec_driver_sql(
                    "INSERT INTO transaction_probe VALUES (2)"
                )

            async with transactions.begin():
                connection = await session.connection()
                result = await connection.exec_driver_sql(
                    "SELECT value FROM transaction_probe ORDER BY value"
                )
                assert result.scalars().all() == ([1, 2] if failure is None else [2])
    finally:
        await engine.dispose()
