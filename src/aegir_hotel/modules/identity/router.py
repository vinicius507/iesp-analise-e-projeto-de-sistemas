from typing import Annotated

from fastapi import APIRouter, Depends

from aegir_hotel.core.errors import DomainError
from aegir_hotel.http.csrf import require_csrf
from aegir_hotel.http.dependencies import RequireJSON
from aegir_hotel.http.validation import ValidationErrorResponse
from aegir_hotel.modules.identity.cookies import AuthCookies
from aegir_hotel.modules.identity.dependencies import Authenticator, authenticate
from aegir_hotel.modules.identity.domain import Sessao, Usuario
from aegir_hotel.modules.identity.errors import (
    CredenciaisInvalidas,
    EmailJaCadastrado,
    NaoAutorizado,
)
from aegir_hotel.modules.identity.schema import AutenticacaoUsuario, CadastroUsuario
from aegir_hotel.modules.identity.service import IdentidadeService
from aegir_hotel.modules.identity.tokens import TokensService

ERROR_STATUSES: dict[type[DomainError], int] = {
    CredenciaisInvalidas: 401,
    NaoAutorizado: 401,
    EmailJaCadastrado: 409,
}

router = APIRouter(
    prefix="/api/auth",
    tags=["identidade"],
    dependencies=[Depends(require_csrf)],
)


@router.post(
    "/register",
    status_code=201,
    responses={
        422: {"model": ValidationErrorResponse, "description": "Entrada inválida."}
    },
    dependencies=[Depends(RequireJSON)],
)
async def register(
    data: CadastroUsuario,
    service: Annotated[IdentidadeService, Depends()],
) -> Usuario:
    return await service.cadastrar(data)


@router.post(
    "/login",
    status_code=204,
    responses={
        422: {"model": ValidationErrorResponse, "description": "Entrada inválida."}
    },
    dependencies=[Depends(RequireJSON)],
)
async def login(
    data: AutenticacaoUsuario,
    service: Annotated[IdentidadeService, Depends()],
    tokens: Annotated[TokensService, Depends()],
    cookies: Annotated[AuthCookies, Depends()],
) -> None:
    usuario = await service.autenticar(data)
    cookies.set(tokens.sign(usuario))


@router.get("/me")
async def me(
    sessao: Annotated[Sessao, Depends(authenticate)],
) -> Sessao:
    return sessao


@router.post("/refresh", status_code=204)
async def refresh(
    authenticator: Annotated[Authenticator, Depends()],
    tokens: Annotated[TokensService, Depends()],
    cookies: Annotated[AuthCookies, Depends()],
) -> None:
    usuario = await authenticator.refresh()
    cookies.set(tokens.sign(usuario))


@router.post("/logout", status_code=204)
async def logout(cookies: Annotated[AuthCookies, Depends()]) -> None:
    cookies.delete()
