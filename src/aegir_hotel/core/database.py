from collections.abc import AsyncGenerator
from typing import Annotated, ClassVar, Protocol, cast

from fastapi import Depends, FastAPI, Request
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import MetaData, SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

from aegir_hotel.core.config import Settings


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


class DatabaseState(Protocol):
    session_factory: async_sessionmaker[AsyncSession]


async def get_session(request: Request) -> AsyncGenerator[AsyncSession]:
    app = cast(FastAPI, request.scope["app"])
    state = cast(DatabaseState, cast(object, app.state))

    async with state.session_factory() as session:
        yield session


DatabaseSession = Annotated[AsyncSession, Depends(get_session)]
