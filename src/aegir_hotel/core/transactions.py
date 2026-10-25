from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.exc import IntegrityError
from sqlmodel.ext.asyncio.session import AsyncSession

from aegir_hotel.core.database import DatabaseSession


class UniqueConstraintViolationError(Exception):
    def __init__(self, constraint: str | None) -> None:
        super().__init__("Unique constraint violated in persistence.")
        self.constraint: str | None = constraint


class TransactionService:
    def __init__(self, session: DatabaseSession) -> None:
        self._session: AsyncSession = session

    @asynccontextmanager
    async def begin(self) -> AsyncGenerator[None]:
        """Commit on success; roll back on failure, including during commit."""
        try:
            async with self._session.begin():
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
