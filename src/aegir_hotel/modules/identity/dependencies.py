from typing import Annotated, Literal

from fastapi import Depends

from aegir_hotel.modules.identity.cookies import AuthCookies
from aegir_hotel.modules.identity.domain import IdentificacaoUsuario
from aegir_hotel.modules.identity.errors import NaoAutorizado
from aegir_hotel.modules.identity.service import IdentidadeService
from aegir_hotel.security.tokens import InvalidTokenError, Tokens


class Authenticator:
    def __init__(
        self,
        cookies: Annotated[AuthCookies, Depends(AuthCookies)],
        tokens: Annotated[Tokens, Depends(Tokens)],
        service: Annotated[IdentidadeService, Depends(IdentidadeService)],
    ) -> None:
        self._cookies: AuthCookies = cookies
        self._tokens: Tokens = tokens
        self._service: IdentidadeService = service

    async def identify(
        self, kind: Literal["access", "refresh"]
    ) -> IdentificacaoUsuario:
        token = (
            self._cookies.read_access()
            if kind == "access"
            else self._cookies.read_refresh()
        )

        try:
            usuario_id = self._tokens.validate(token, kind)
        except InvalidTokenError as exc:
            raise NaoAutorizado from exc
        return await self._service.identificar(usuario_id)
