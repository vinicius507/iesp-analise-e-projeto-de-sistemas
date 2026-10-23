from typing import Annotated

from fastapi import APIRouter, Depends

from aegir_hotel.core.errors import DomainError
from aegir_hotel.http.csrf import proteger_escrita
from aegir_hotel.http.dependencies import RequireJSON
from aegir_hotel.http.validation import RespostaValidacao
from aegir_hotel.modules.identity.cookies import AuthCookies
from aegir_hotel.modules.identity.dependencies import Autenticacao
from aegir_hotel.modules.identity.errors import (
    CredenciaisInvalidas,
    EmailJaCadastrado,
    NaoAutorizado,
)
from aegir_hotel.modules.identity.schema import (
    FazerLogin,
    RegistrarUsuario,
    UsuarioPublico,
)
from aegir_hotel.modules.identity.service import IdentidadeService
from aegir_hotel.security.tokens import Tokens

ERROR_STATUSES: dict[type[DomainError], int] = {
    CredenciaisInvalidas: 401,
    NaoAutorizado: 401,
    EmailJaCadastrado: 409,
}

router = APIRouter(
    prefix="/api/auth",
    tags=["identidade"],
    dependencies=[Depends(proteger_escrita)],
)

Service = Annotated[IdentidadeService, Depends(IdentidadeService)]
TokenService = Annotated[Tokens, Depends(Tokens)]
Cookies = Annotated[AuthCookies, Depends(AuthCookies)]
Authentication = Annotated[Autenticacao, Depends(Autenticacao)]


@router.post(
    "/register",
    status_code=201,
    response_model=UsuarioPublico,
    responses={422: {"model": RespostaValidacao, "description": "Entrada inválida."}},
    dependencies=[Depends(RequireJSON)],
)
async def registrar(dados: RegistrarUsuario, service: Service) -> UsuarioPublico:
    usuario = await service.registrar(dados)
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
    responses={422: {"model": RespostaValidacao, "description": "Entrada inválida."}},
    dependencies=[Depends(RequireJSON)],
)
async def login(
    dados: FazerLogin,
    service: Service,
    tokens: TokenService,
    cookies: Cookies,
) -> None:
    usuario_id = await service.autenticar(dados)
    cookies.set(tokens.sign(usuario_id, "access"), tokens.sign(usuario_id, "refresh"))


@router.get("/me", response_model=UsuarioPublico)
async def identificar(autenticacao: Authentication) -> UsuarioPublico:
    usuario = await autenticacao.identificar("access")
    return UsuarioPublico(
        id=usuario.id,
        nome=usuario.nome,
        email=usuario.email,
        criado_em=usuario.criado_em,
        atualizado_em=usuario.atualizado_em,
    )


@router.post("/refresh", status_code=204)
async def renovar(
    autenticacao: Authentication,
    tokens: TokenService,
    cookies: Cookies,
) -> None:
    usuario = await autenticacao.identificar("refresh")
    cookies.set(tokens.sign(usuario.id, "access"), tokens.sign(usuario.id, "refresh"))


@router.post("/logout", status_code=204)
async def logout(cookies: Cookies) -> None:
    cookies.delete()
