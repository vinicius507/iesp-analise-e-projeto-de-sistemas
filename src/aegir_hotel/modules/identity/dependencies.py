from typing import Annotated

from fastapi import Depends

from aegir_hotel.modules.identity.cookies import AuthCookies
from aegir_hotel.modules.identity.domain import UsuarioAutenticado
from aegir_hotel.modules.identity.errors import NaoAutorizado
from aegir_hotel.modules.identity.service import IdentidadeService
from aegir_hotel.modules.identity.tokens import InvalidTokenError, TokensService


def authenticate(
    cookies: Annotated[AuthCookies, Depends()],
    tokens: Annotated[TokensService, Depends()],
) -> UsuarioAutenticado:
    """Read the authenticated user from the access token, without the database."""
    try:
        return tokens.validate_access(cookies.read_access())
    except InvalidTokenError as exc:
        raise NaoAutorizado from exc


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

    async def refresh(self) -> UsuarioAutenticado:
        """Validate the refresh token and load the current user data."""
        try:
            usuario_id = self._tokens.validate_refresh(self._cookies.read_refresh())
        except InvalidTokenError as exc:
            raise NaoAutorizado from exc
        return await self._service.identificar(usuario_id)
