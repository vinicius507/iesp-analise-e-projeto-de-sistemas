from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Literal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from aegir_hotel.core.database import DatabaseSession


class UniqueConstraintViolationError(Exception):
    def __init__(self, constraint: str | None) -> None:
        super().__init__("Unique constraint violated in persistence.")
        self.constraint: str | None = constraint


class TransactionService:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    @asynccontextmanager
    async def begin(
        self,
        *,
        ator: UUID | Literal["sistema"] | None = None,
    ) -> AsyncGenerator[None]:
        """
        Commit on success; roll back on failure, including during commit.

        Writing to reservas requires `ator`, read by the audit trigger (ADR 0017).
        """
        try:
            async with self._session.begin():
                if ator is not None:
                    _ = await self._session.execute(
                        select(func.set_config("app.ator", str(ator), True))
                    )
                yield
        except IntegrityError as exc:
            if getattr(exc.orig, "sqlstate", None) == "23505":
                constraint = getattr(
                    getattr(exc.orig, "diag", None),
                    "constraint_name",
                    None,
                )

                raise UniqueConstraintViolationError(
                    constraint if isinstance(constraint, str) else None
                ) from exc
            raise
