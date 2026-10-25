from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

from aegir_hotel.core.config import Settings
from aegir_hotel.core.database import create_engine
from aegir_hotel.http.errors import register_domain_handlers
from aegir_hotel.http.validation import register_validation_handler
from aegir_hotel.modules.health.router import router
from aegir_hotel.modules.identity.router import ERROR_STATUSES
from aegir_hotel.modules.identity.router import router as identity_router
from aegir_hotel.security.passwords import PasswordService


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
            await PasswordService.initialize(app)
            yield
        finally:
            await engine.dispose()

    app = FastAPI(title="Aegir Hotel", lifespan=lifespan)
    register_domain_handlers(app, ERROR_STATUSES)
    register_validation_handler(app)
    app.include_router(router)
    app.include_router(identity_router)
    return app
