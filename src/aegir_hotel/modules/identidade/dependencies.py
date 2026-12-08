from typing import Annotated

from fastapi import Depends, Security

from aegir_hotel.core.transactions import TransactionService
from aegir_hotel.http.errors import handles_exception
from aegir_hotel.modules.identidade.cookies import (
    ACCESS_COOKIE_SCHEME,
    AuthCookiesService,
)
from aegir_hotel.modules.identidade.domain import Sessao
from aegir_hotel.modules.identidade.errors import NaoAutenticado
from aegir_hotel.modules.identidade.service import IdentidadeService
from aegir_hotel.modules.identidade.tokens import InvalidTokenError, TokensService


@handles_exception(NaoAutenticado, status_code=401)
def get_sessao_atual(
    cookies: Annotated[AuthCookiesService, Depends()],
    tokens: Annotated[TokensService, Depends()],
    _cookie_scheme: Annotated[str | None, Security(ACCESS_COOKIE_SCHEME)],
) -> Sessao:
    """
    Read the session from the access token, without the database.
    """

    try:
        return tokens.validate_access(cookies.read_access())
    except InvalidTokenError as exc:
        raise NaoAutenticado from exc


SessaoAtual = Annotated[Sessao, Depends(get_sessao_atual)]


@handles_exception(NaoAutenticado, status_code=401)
async def get_sessao_ativa(
    sessao: SessaoAtual,
    identidade: Annotated[IdentidadeService, Depends()],
    transactions: Annotated[TransactionService, Depends()],
) -> Sessao:
    """
    The session of a conta not excluída, checked in the database (ADR 0028).

    The access token of a conta excluída is valid for up to 5 minutes: routes
    that write declare this dependency instead of `SessaoAtual`.
    """

    async with transactions.begin():
        await identidade.exigir_ativo(sessao.usuario.id)
    return sessao


SessaoAtiva = Annotated[Sessao, Depends(get_sessao_ativa)]
