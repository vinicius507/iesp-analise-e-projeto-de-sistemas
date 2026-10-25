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
