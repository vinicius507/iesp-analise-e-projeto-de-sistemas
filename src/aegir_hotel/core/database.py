from collections.abc import AsyncGenerator
from functools import cache
from typing import Annotated, ClassVar

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlmodel import MetaData, SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

from aegir_hotel.core.config import Settings, get_settings


class Base(SQLModel):
    metadata: ClassVar[MetaData] = MetaData(  # pyright: ignore[reportIncompatibleVariableOverride]
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


def create_engine(settings: Settings):
    return create_async_engine(
        settings.database_url.encoded_string(),
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 3},
    )


@cache
def get_engine() -> AsyncEngine:
    # Settings is not hashable, so the engine reads it instead of depending on it.
    settings = get_settings()
    return create_engine(settings)


async def get_session(
    engine: Annotated[AsyncEngine, Depends(get_engine)],
) -> AsyncGenerator[AsyncSession]:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session


DatabaseSession = Annotated[AsyncSession, Depends(get_session)]
