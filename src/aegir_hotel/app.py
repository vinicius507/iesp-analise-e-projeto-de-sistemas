import asyncio
import logging
from collections.abc import Callable
from contextlib import asynccontextmanager, suppress
from importlib.metadata import version

from fastapi import FastAPI
from fastapi.routing import APIRoute
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from aegir_hotel.core.config import Settings, get_settings
from aegir_hotel.core.database import get_engine
from aegir_hotel.http.routing import API_PREFIX
from aegir_hotel.http.validation import register_validation_handler
from aegir_hotel.modules.aparencia import router as aparencia
from aegir_hotel.modules.catalogo import router as catalogo
from aegir_hotel.modules.conta import router as conta
from aegir_hotel.modules.health import router as health
from aegir_hotel.modules.identidade import router as identidade
from aegir_hotel.modules.pagamentos import router as pagamentos
from aegir_hotel.modules.preferencias import router as preferencias
from aegir_hotel.modules.reservas import router as reservas
from aegir_hotel.modules.reservas.service import executar_expiracao

logger = logging.getLogger(__name__)

DESCRIPTION = """
API de reservas e atendimento do Aegir Hotel.

## Mesma origem

A API e o frontend compartilham a mesma origem, incluindo a porta. Não há CORS.

## Autenticação

A autenticação emite a sessão em cookies `HttpOnly`: `access_token`, de curta
duração, enviado a todas as rotas sob `/api`, e `refresh_token`, usado na
renovação e restrito ao caminho `/api/auth`. O servidor emite e remove os
cookies; o cliente não os lê nem os preenche. O navegador os envia automaticamente, inclusive pelo "Try it out".

## Corpo das requisições

Operações com corpo exigem `Content-Type: application/json`, exceto o envio
de imagens da aparência, que recebe os bytes da imagem.

## Erros

Erros respondem `{"detail": "<mensagem>"}`, com uma mensagem pública em
português. Erros de entrada (422) respondem `detail` como uma lista de erros com
`loc`, `type` e `msg`.

Para documentar novas rotas, siga o
[guia de arquitetura](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/blob/develop/docs/ARQUITETURA.md#http-e-openapi).
"""

TAGS = [
    *identidade.TAGS,
    *aparencia.TAGS,
    *preferencias.TAGS,
    *conta.TAGS,
    *catalogo.TAGS,
    *reservas.TAGS,
    *pagamentos.TAGS,
    *health.TAGS,
]


def operation_id(route: APIRoute) -> str:
    """Use the endpoint function name as the operationId."""

    return route.name


async def run_expiration_loop(engine: AsyncEngine, settings: Settings) -> None:
    while True:
        await asyncio.sleep(settings.expiration_interval_seconds)
        try:
            async with AsyncSession(engine, expire_on_commit=False) as session:
                _ = await executar_expiracao(session, settings)
        except Exception as exc:
            logger.error("Reserva expiration failed: %s", type(exc).__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Resolving settings and engine validates the environment before accepting requests.
    resolve_settings: Callable[[], Settings] = app.dependency_overrides.get(
        get_settings, get_settings
    )
    resolve_engine: Callable[[], AsyncEngine] = app.dependency_overrides.get(
        get_engine, get_engine
    )
    settings = resolve_settings()
    engine = resolve_engine()
    task: asyncio.Task[None] | None = None
    try:
        if settings.expiration_interval_seconds > 0:
            task = asyncio.create_task(run_expiration_loop(engine, settings))
        yield
    finally:
        if task is not None:
            _ = task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Aegir Hotel",
        description=DESCRIPTION,
        version=version("aegir-hotel"),
        openapi_tags=TAGS,
        generate_unique_id_function=operation_id,
        lifespan=lifespan,
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=f"{API_PREFIX}/redoc",
        openapi_url=f"{API_PREFIX}/openapi.json",
    )
    register_validation_handler(app)
    app.include_router(health.router, prefix=API_PREFIX)
    app.include_router(identidade.router, prefix=API_PREFIX)
    app.include_router(aparencia.router, prefix=API_PREFIX)
    app.include_router(preferencias.router, prefix=API_PREFIX)
    app.include_router(conta.router, prefix=API_PREFIX)
    app.include_router(catalogo.router, prefix=API_PREFIX)
    app.include_router(reservas.router, prefix=API_PREFIX)
    app.include_router(pagamentos.router, prefix=API_PREFIX)
    return app
