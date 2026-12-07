from typing import Annotated

from fastapi import Depends, Security

from aegir_hotel.http.dependencies import require_json
from aegir_hotel.http.errors import handles_exception
from aegir_hotel.http.routing import APIRouter
from aegir_hotel.modules.identidade.alteracoes_email import AlteracaoEmailService
from aegir_hotel.modules.identidade.cookies import (
    REFRESH_COOKIE_SCHEME,
    AuthCookiesService,
)
from aegir_hotel.modules.identidade.dependencies import SessaoAtiva, SessaoAtual
from aegir_hotel.modules.identidade.domain import Sessao, Usuario
from aegir_hotel.modules.identidade.errors import (
    CredenciaisInvalidas,
    EmailJaCadastrado,
    NaoAutenticado,
    SenhaAtualIncorreta,
    TokenConfirmacaoEmailInvalido,
    TokenRecuperacaoInvalido,
)
from aegir_hotel.modules.identidade.recuperacoes import RecuperacaoSenhaService
from aegir_hotel.modules.identidade.schemas import (
    AlteracaoNome,
    AutenticacaoUsuario,
    CadastroUsuario,
    ConfirmacaoEmail,
    RedefinicaoSenha,
    SolicitacaoAlteracaoEmail,
    SolicitacaoRecuperacaoSenha,
    TrocaSenha,
)
from aegir_hotel.modules.identidade.service import IdentidadeService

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

router = APIRouter(prefix="/auth", tags=[tag["name"] for tag in TAGS])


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
    cookies: Annotated[AuthCookiesService, Depends()],
) -> None:
    tokens = await service.autenticar(data)

    cookies.set(tokens)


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
    service: Annotated[RecuperacaoSenhaService, Depends()],
) -> None:
    await service.solicitar(data.email)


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
    service: Annotated[RecuperacaoSenhaService, Depends()],
) -> None:
    await service.redefinir(data)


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
async def me(sessao: SessaoAtual) -> Sessao:
    return sessao


@router.patch(
    "/me",
    summary="Alterar nome",
    description=(
        "Altera o nome do usuário da sessão e emite uma nova sessão nos cookies, "
        "com o nome novo. A sessão continua neste navegador."
    ),
    response_model=Usuario,
    response_description="Usuário com o nome novo.",
    responses={200: {"content": {"application/json": {"example": USUARIO_EXAMPLE}}}},
    dependencies=[Depends(require_json)],
)
@handles_exception(NaoAutenticado, status_code=401)
async def change_name(
    data: AlteracaoNome,
    sessao: SessaoAtiva,
    service: Annotated[IdentidadeService, Depends()],
    cookies: Annotated[AuthCookiesService, Depends()],
) -> Usuario:
    usuario, tokens = await service.alterar_nome(sessao.usuario.id, data)

    cookies.set(tokens)
    return usuario


@router.post(
    "/change-password",
    summary="Trocar senha",
    description=(
        "Troca a senha do usuário da sessão, a partir da senha atual, e emite uma "
        "nova sessão nos cookies: este navegador continua autenticado. O refresh "
        "dos outros dispositivos passa a ser recusado, e os links de recuperação "
        "abertos deixam de valer. A resposta não tem corpo."
    ),
    status_code=204,
    response_description="Senha trocada e nova sessão emitida nos cookies.",
    dependencies=[Depends(require_json)],
)
@handles_exception(SenhaAtualIncorreta, status_code=403)
@handles_exception(NaoAutenticado, status_code=401)
async def change_password(
    data: TrocaSenha,
    sessao: SessaoAtiva,
    service: Annotated[IdentidadeService, Depends()],
    cookies: Annotated[AuthCookiesService, Depends()],
) -> None:
    tokens = await service.trocar_senha(sessao.usuario.id, data)

    cookies.set(tokens)


@router.post(
    "/change-email",
    summary="Solicitar alteração de e-mail",
    description=(
        "Envia ao novo e-mail um link com um token de confirmação de e-mail, de "
        "uso único e válido por 30 minutos. O e-mail atual recebe um aviso. O "
        "e-mail só muda na confirmação; até lá, o e-mail atual continua valendo. "
        "Toda solicitação invalida as alterações de e-mail abertas do usuário. "
        "Com um e-mail já cadastrado, mesmo o atual, a API responde o mesmo `204` "
        "e não envia mensagem. A entrega não é garantida. A resposta não tem "
        "corpo."
    ),
    status_code=204,
    response_description="Solicitação recebida.",
    dependencies=[Depends(require_json)],
)
@handles_exception(SenhaAtualIncorreta, status_code=403)
@handles_exception(NaoAutenticado, status_code=401)
async def change_email(
    data: SolicitacaoAlteracaoEmail,
    sessao: SessaoAtiva,
    service: Annotated[AlteracaoEmailService, Depends()],
) -> None:
    await service.solicitar(sessao.usuario.id, data)


@router.post(
    "/confirm-email",
    summary="Confirmar e-mail",
    description=(
        "Conclui a alteração de e-mail: o novo e-mail do token passa a ser o das "
        "credenciais. As demais alterações de e-mail abertas do usuário e os links "
        "de recuperação abertos deixam de valer. A confirmação não autentica o "
        "usuário e mantém as sessões. Com o novo e-mail em uso por outra conta, a "
        "API responde `409` e o token continua válido."
    ),
    status_code=204,
    response_description="E-mail confirmado.",
    dependencies=[Depends(require_json)],
)
@handles_exception(TokenConfirmacaoEmailInvalido, status_code=400)
@handles_exception(EmailJaCadastrado, status_code=409)
async def confirm_email(
    data: ConfirmacaoEmail,
    service: Annotated[AlteracaoEmailService, Depends()],
) -> None:
    await service.confirmar(data)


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
    dependencies=[Security(REFRESH_COOKIE_SCHEME)],
)
@handles_exception(NaoAutenticado, status_code=401)
async def refresh(
    service: Annotated[IdentidadeService, Depends()],
    cookies: Annotated[AuthCookiesService, Depends()],
) -> None:
    refresh_token = cookies.read_refresh()
    tokens = await service.renovar(refresh_token)

    cookies.set(tokens)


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
async def logout(cookies: Annotated[AuthCookiesService, Depends()]) -> None:
    cookies.delete()
