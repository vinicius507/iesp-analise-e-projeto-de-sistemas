from typing import Annotated

from fastapi import APIRouter, Depends

from aegir_hotel.core.errors import DomainError
from aegir_hotel.http.csrf import require_csrf
from aegir_hotel.http.dependencies import RequireJSON
from aegir_hotel.http.validation import ValidationErrorResponse
from aegir_hotel.modules.identity.cookies import AuthCookies
from aegir_hotel.modules.identity.dependencies import Authenticator
from aegir_hotel.modules.identity.errors import (
    CredenciaisInvalidas,
    EmailJaCadastrado,
    NaoAutorizado,
)
from aegir_hotel.modules.identity.schema import (
    AutenticacaoUsuario,
    CadastroUsuario,
    UsuarioPublico,
)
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
    response_model=UsuarioPublico,
    responses={
        422: {"model": ValidationErrorResponse, "description": "Entrada inválida."}
    },
    dependencies=[Depends(RequireJSON)],
)
async def register(
    data: CadastroUsuario,
    service: Annotated[IdentidadeService, Depends()],
) -> UsuarioPublico:
    usuario = await service.cadastrar(data)

    return UsuarioPublico(
        id=usuario.id,
        nome=usuario.nome,
        email=usuario.email,
        criado_em=usuario.criado_em,
        atualizado_em=usuario.atualizado_em,
    )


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
    usuario_id = await service.autenticar(data)
    cookies.set(tokens.sign(usuario_id))


@router.get("/me", response_model=UsuarioPublico)
async def me(authenticator: Annotated[Authenticator, Depends()]) -> UsuarioPublico:
    usuario = await authenticator.identify("access")

    return UsuarioPublico(
        id=usuario.id,
        nome=usuario.nome,
        email=usuario.email,
        criado_em=usuario.criado_em,
        atualizado_em=usuario.atualizado_em,
    )


@router.post("/refresh", status_code=204)
async def refresh(
    authenticator: Annotated[Authenticator, Depends()],
    tokens: Annotated[TokensService, Depends()],
    cookies: Annotated[AuthCookies, Depends()],
) -> None:
    usuario = await authenticator.identify("refresh")
    cookies.set(tokens.sign(usuario.id))


@router.post("/logout", status_code=204)
async def logout(cookies: Annotated[AuthCookies, Depends()]) -> None:
    cookies.delete()
