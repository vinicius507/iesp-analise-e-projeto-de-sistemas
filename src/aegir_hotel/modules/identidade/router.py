from typing import Annotated

from fastapi import Depends

from aegir_hotel.http.dependencies import require_json
from aegir_hotel.http.errors import handles_exception
from aegir_hotel.http.routing import APIRouter
from aegir_hotel.modules.identidade.cookies import AuthCookies
from aegir_hotel.modules.identidade.dependencies import Authenticator, get_session
from aegir_hotel.modules.identidade.domain import Sessao, Usuario
from aegir_hotel.modules.identidade.errors import (
    CredenciaisInvalidas,
    EmailJaCadastrado,
    TokenRecuperacaoInvalido,
)
from aegir_hotel.modules.identidade.schemas import (
    AutenticacaoUsuario,
    CadastroUsuario,
    RedefinicaoSenha,
    SolicitacaoRecuperacaoSenha,
)
from aegir_hotel.modules.identidade.service import IdentidadeService
from aegir_hotel.modules.identidade.tokens import TokensService

USUARIO_EXAMPLE = {
    "id": "0199a3c4-5e6f-7a8b-9c0d-1e2f3a4b5c6d",
    "nome": "Ana Souza",
    "email": "ana@example.com",
    "criado_em": "2026-01-15T12:00:00Z",
    "atualizado_em": "2026-01-15T12:00:00Z",
}
SESSAO_EXAMPLE = {
    "usuario": USUARIO_EXAMPLE,
    "emitida_em": "2026-01-15T12:00:00Z",
    "expira_em": "2026-01-15T12:05:00Z",
}

TAGS = [
    {
        "name": "Identidade",
        "description": "Cadastro, autenticação e sessão de usuários.",
    },
]

router = APIRouter(prefix="/api/auth", tags=[tag["name"] for tag in TAGS])


@router.post(
    "/register",
    summary="Cadastrar usuário",
    description=(
        "Cadastra um usuário a partir do nome e das credenciais. O e-mail é "
        "normalizado em minúsculas e deve ser único. O cadastro não autentica "
        "o usuário."
    ),
    status_code=201,
    response_description="Usuário cadastrado.",
    responses={201: {"content": {"application/json": {"example": USUARIO_EXAMPLE}}}},
    dependencies=[Depends(require_json)],
)
@handles_exception(EmailJaCadastrado, status_code=409)
async def register(
    data: CadastroUsuario,
    service: Annotated[IdentidadeService, Depends()],
) -> Usuario:
    return await service.cadastrar(data)


@router.post(
    "/login",
    summary="Autenticar usuário",
    description=(
        "Autentica o usuário por suas credenciais e emite a sessão nos cookies "
        "`HttpOnly` `access_token` e `refresh_token`. A resposta não tem corpo. "
        "A falha não indica se o e-mail está cadastrado."
    ),
    status_code=204,
    response_description="Sessão emitida nos cookies.",
    dependencies=[Depends(require_json)],
)
@handles_exception(CredenciaisInvalidas, status_code=401)
async def login(
    data: AutenticacaoUsuario,
    service: Annotated[IdentidadeService, Depends()],
    tokens: Annotated[TokensService, Depends()],
    cookies: Annotated[AuthCookies, Depends()],
) -> None:
    usuario = await service.autenticar(data)
    auth_tokens = tokens.sign(usuario)

    cookies.set(auth_tokens)


@router.post(
    "/forgot-password",
    summary="Solicitar recuperação de senha",
    description=(
        "Envia ao e-mail informado um link com um token de recuperação de uso "
        "único, válido por 30 minutos. A resposta é a mesma com o e-mail "
        "cadastrado ou não, e a entrega não é garantida: se a mensagem não "
        "chegar, solicite novamente. Os links já enviados continuam válidos."
    ),
    status_code=204,
    response_description="Solicitação recebida.",
    dependencies=[Depends(require_json)],
)
async def forgot_password(
    data: SolicitacaoRecuperacaoSenha,
    service: Annotated[IdentidadeService, Depends()],
) -> None:
    await service.solicitar_recuperacao_senha(data.email)


@router.post(
    "/reset-password",
    summary="Redefinir senha",
    description=(
        "Conclui a recuperação de senha: define a nova senha a partir do token "
        "de recuperação e invalida os demais tokens abertos do usuário. Uma "
        "entrada inválida não consome o token. A redefinição não autentica o "
        "usuário."
    ),
    status_code=204,
    response_description="Senha redefinida.",
    dependencies=[Depends(require_json)],
)
@handles_exception(TokenRecuperacaoInvalido, status_code=400)
async def reset_password(
    data: RedefinicaoSenha,
    service: Annotated[IdentidadeService, Depends()],
) -> None:
    await service.redefinir_senha(data)


@router.get(
    "/me",
    summary="Consultar sessão",
    description=(
        "Devolve a sessão do cookie `access_token`, com os dados do usuário "
        "no momento da emissão, sem consultar o banco. Use `expira_em` para "
        "agendar a renovação."
    ),
    response_description="Sessão atual.",
    responses={200: {"content": {"application/json": {"example": SESSAO_EXAMPLE}}}},
)
async def me(
    sessao: Annotated[Sessao, Depends(get_session)],
) -> Sessao:
    return sessao


@router.post(
    "/refresh",
    summary="Renovar sessão",
    description=(
        "Valida o cookie `refresh_token` e emite uma nova sessão nos cookies, "
        "com os dados atuais do usuário. A resposta não tem corpo. Um refresh "
        "emitido antes da última redefinição de senha é recusado."
    ),
    status_code=204,
    response_description="Nova sessão emitida nos cookies.",
)
async def refresh(
    authenticator: Annotated[Authenticator, Depends()],
    tokens: Annotated[TokensService, Depends()],
    cookies: Annotated[AuthCookies, Depends()],
) -> None:
    usuario = await authenticator.refresh()
    auth_tokens = tokens.sign(usuario)

    cookies.set(auth_tokens)


@router.post(
    "/logout",
    summary="Sair",
    description=(
        "Remove os cookies da sessão deste navegador. A sessão já emitida não "
        "é revogada e continua válida até `expira_em`."
    ),
    status_code=204,
    response_description="Cookies removidos deste navegador.",
)
async def logout(cookies: Annotated[AuthCookies, Depends()]) -> None:
    cookies.delete()
