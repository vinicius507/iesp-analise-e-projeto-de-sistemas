from collections.abc import AsyncGenerator
from functools import cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from aegir_hotel.core.config import Settings, get_settings


class Base(DeclarativeBase):
    """Base of the generated tables; the schema comes from the SQL migrations."""


def create_engine(settings: Settings):
    return create_async_engine(
        settings.database_url.encoded_string(),
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 3, "options": "-c timezone=UTC"},
    )


@cache
def get_engine() -> AsyncEngine:
    settings = get_settings()

    return create_engine(settings)


async def get_session(
    engine: Annotated[AsyncEngine, Depends(get_engine)],
) -> AsyncGenerator[AsyncSession]:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session


DatabaseSession = Annotated[AsyncSession, Depends(get_session)]
