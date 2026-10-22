from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

from aegir_hotel.core.config import Settings
from aegir_hotel.core.database import create_engine
from aegir_hotel.modules.health.router import router


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings if settings is not None else Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = create_engine(settings)
        app.state.settings = settings
        app.state.session_factory = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )
        try:
            yield
        finally:
            await engine.dispose()

    app = FastAPI(title="Aegir Hotel", lifespan=lifespan)
    app.include_router(router)
    return app
