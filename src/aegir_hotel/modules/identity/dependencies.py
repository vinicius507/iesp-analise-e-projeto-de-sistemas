from typing import Annotated

from fastapi import Depends

from aegir_hotel.http.errors import handles_exception
from aegir_hotel.modules.identity.cookies import AuthCookies
from aegir_hotel.modules.identity.domain import Sessao, Usuario
from aegir_hotel.modules.identity.errors import NaoAutenticado
from aegir_hotel.modules.identity.service import IdentidadeService
from aegir_hotel.modules.identity.tokens import InvalidTokenError, TokensService


@handles_exception(NaoAutenticado, status_code=401)
def get_session(
    cookies: Annotated[AuthCookies, Depends()],
    tokens: Annotated[TokensService, Depends()],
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
    ) -> None:
        self._cookies: AuthCookies = cookies
        self._tokens: TokensService = tokens
        self._service: IdentidadeService = service

    async def refresh(self) -> Usuario:
        """Validate the refresh token and load the current user data."""
        try:
            usuario_id = self._tokens.validate_refresh(self._cookies.read_refresh())
        except InvalidTokenError as exc:
            raise NaoAutenticado from exc
        return await self._service.identificar(usuario_id)
