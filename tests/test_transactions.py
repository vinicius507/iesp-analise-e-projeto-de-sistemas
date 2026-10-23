import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel.ext.asyncio.session import AsyncSession

from aegir_hotel.core.config import Settings
from aegir_hotel.core.database import create_engine
from aegir_hotel.core.transactions import (
    TransactionService,
    UniqueConstraintViolationError,
)

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("falha", [None, "corpo", "commit", "outra_constraint"])
async def test_transacao_confirma_ou_desfaz_e_permite_reutilizar_sessao(
    database_url, falha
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

            async def escrever():
                async with transactions.begin():
                    connection = await session.connection()
                    await connection.exec_driver_sql(
                        "INSERT INTO transaction_probe VALUES (1)"
                    )
                    if falha == "corpo":
                        raise ValueError("Falha no caso de uso.")
                    if falha == "commit":
                        # A constraint adiada só falha ao confirmar a transação.
                        await connection.exec_driver_sql(
                            "INSERT INTO transaction_probe VALUES (1)"
                        )
                    if falha == "outra_constraint":
                        await connection.exec_driver_sql(
                            "INSERT INTO transaction_probe VALUES (NULL)"
                        )

            if falha == "commit":
                with pytest.raises(UniqueConstraintViolationError) as exc:
                    await escrever()
                assert exc.value.constraint == "uq_transaction_probe"
                assert isinstance(exc.value.__cause__, IntegrityError)
            elif falha == "corpo":
                with pytest.raises(ValueError, match="Falha no caso de uso"):
                    await escrever()
            elif falha == "outra_constraint":
                with pytest.raises(IntegrityError):
                    await escrever()
            else:
                await escrever()

            async with transactions.begin():
                connection = await session.connection()
                result = await connection.exec_driver_sql(
                    "SELECT value FROM transaction_probe"
                )
                assert result.scalars().all() == ([1] if falha is None else [])
                await connection.exec_driver_sql(
                    "INSERT INTO transaction_probe VALUES (2)"
                )

            async with transactions.begin():
                connection = await session.connection()
                result = await connection.exec_driver_sql(
                    "SELECT value FROM transaction_probe ORDER BY value"
                )
                assert result.scalars().all() == ([1, 2] if falha is None else [2])
    finally:
        await engine.dispose()
