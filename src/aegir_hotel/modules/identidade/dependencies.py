from typing import Annotated

from fastapi import Depends, Security

from aegir_hotel.http.errors import handles_exception
from aegir_hotel.modules.identidade.cookies import (
    ACCESS_COOKIE_SCHEME,
    AuthCookiesService,
)
from aegir_hotel.modules.identidade.domain import Sessao
from aegir_hotel.modules.identidade.errors import NaoAutenticado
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
