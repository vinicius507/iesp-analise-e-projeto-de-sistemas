from contextlib import asynccontextmanager
from importlib.metadata import version

from fastapi import FastAPI
from fastapi.routing import APIRoute
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

from aegir_hotel.core.config import Settings
from aegir_hotel.core.database import create_engine
from aegir_hotel.http.validation import register_validation_handler
from aegir_hotel.modules.health.router import TAG as HEALTH_TAG
from aegir_hotel.modules.health.router import router
from aegir_hotel.modules.identity.router import TAG as IDENTITY_TAG
from aegir_hotel.modules.identity.router import router as identity_router
from aegir_hotel.modules.identity.senhas import SenhaService

DESCRIPTION = """
API de reservas e atendimento do Aegir Hotel.

## Mesma origem

A API e o frontend compartilham a mesma origem, incluindo a porta. Não há CORS.

## Autenticação

A autenticação emite a sessão em cookies `HttpOnly`, restritos ao caminho
`/api/auth`: `access_token`, de curta duração, e `refresh_token`, usado na
renovação. O servidor emite e remove os cookies; o cliente não os lê nem os
preenche. O navegador os envia automaticamente, inclusive pelo "Try it out".

## CSRF

Toda escrita exige o header `X-CSRF-Protection: 1` e um `Origin` (ou, na
ausência dele, um `Referer`) igual à origem da API. Leituras não são verificadas.

## Corpo das requisições

Operações com corpo exigem `Content-Type: application/json`.

## Erros

Erros respondem `{"detail": "<mensagem>"}`, com uma mensagem pública em
português. Erros de entrada (422) respondem `detail` como uma lista de erros com
`loc`, `type` e `msg`.

Para documentar novas rotas, siga o
[guia de contribuição](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/blob/develop/CONTRIBUTING.md#documentação-da-api).
"""

TAGS = [
    {
        "name": IDENTITY_TAG,
        "description": "Cadastro, autenticação e sessão de usuários.",
    },
    {
        "name": HEALTH_TAG,
        "description": "Disponibilidade da aplicação e de suas dependências.",
    },
]


def operation_id(route: APIRoute) -> str:
    """Use the endpoint function name as the operationId."""
    return route.name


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
            await SenhaService.initialize(app)
            yield
        finally:
            await engine.dispose()

    app = FastAPI(
        title="Aegir Hotel",
        description=DESCRIPTION,
        version=version("aegir-hotel"),
        openapi_tags=TAGS,
        generate_unique_id_function=operation_id,
        lifespan=lifespan,
    )
    register_validation_handler(app)
    app.include_router(router)
    app.include_router(identity_router)
    return app
