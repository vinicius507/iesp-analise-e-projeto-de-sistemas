from typing import Annotated

from fastapi import Depends, Security

from aegir_hotel.http.errors import handles_exception
from aegir_hotel.modules.identidade.cookies import (
    ACCESS_COOKIE_SCHEME,
    REFRESH_COOKIE_SCHEME,
    AuthCookies,
)
from aegir_hotel.modules.identidade.domain import Sessao, Usuario
from aegir_hotel.modules.identidade.errors import NaoAutenticado
from aegir_hotel.modules.identidade.service import IdentidadeService
from aegir_hotel.modules.identidade.tokens import InvalidTokenError, TokensService


@handles_exception(NaoAutenticado, status_code=401)
def get_session(
    cookies: Annotated[AuthCookies, Depends()],
    tokens: Annotated[TokensService, Depends()],
    _cookie_scheme: Annotated[str | None, Security(ACCESS_COOKIE_SCHEME)],
) -> Sessao:
    """
    Read the session from the access token, without the database.
    """

    access_token = cookies.read_access()

    if access_token is None:
        raise NaoAutenticado

    try:
        return tokens.validate_access(access_token)
    except InvalidTokenError as exc:
        raise NaoAutenticado from exc


@handles_exception(NaoAutenticado, status_code=401)
class Authenticator:
    def __init__(
        self,
        cookies: Annotated[AuthCookies, Depends()],
        tokens: Annotated[TokensService, Depends()],
        service: Annotated[IdentidadeService, Depends()],
        _cookie_scheme: Annotated[str | None, Security(REFRESH_COOKIE_SCHEME)],
    ) -> None:
        self._cookies: AuthCookies = cookies
        self._tokens: TokensService = tokens
        self._service: IdentidadeService = service

    async def refresh(self) -> Usuario:
        """Validate the refresh token and load the current user data."""

        try:
            token = self._tokens.validate_refresh(self._cookies.read_refresh())
        except InvalidTokenError as exc:
            raise NaoAutenticado from exc
        return await self._service.renovar(token.usuario_id, token.emitido_em)
