from urllib.parse import urlsplit

from fastapi import Request, Response
from fastapi.security import APIKeyCookie

from aegir_hotel.core.config import AppSettings, Settings
from aegir_hotel.http.routing import API_PREFIX
from aegir_hotel.modules.identidade.tokens import (
    ACCESS_SECONDS,
    REFRESH_SECONDS,
    AuthTokens,
)

ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "refresh_token"
# Access reaches every API route; refresh stays with the routes that renew or end the session.
COOKIE_PATHS = {
    ACCESS_COOKIE: API_PREFIX,
    REFRESH_COOKIE: f"{API_PREFIX}/auth",
}

# Document the cookies only; AuthCookiesService reads them and errors stay with identidade.
ACCESS_COOKIE_SCHEME = APIKeyCookie(
    name=ACCESS_COOKIE,
    scheme_name="AccessCookie",
    description=(
        "Cookie `HttpOnly` com a sessão, emitido pela autenticação e pela "
        "renovação. O navegador o envia automaticamente; não o preencha "
        "manualmente."
    ),
    auto_error=False,
)
REFRESH_COOKIE_SCHEME = APIKeyCookie(
    name=REFRESH_COOKIE,
    scheme_name="RefreshCookie",
    description=(
        "Cookie `HttpOnly` usado para renovar a sessão, emitido pela "
        "autenticação e pela renovação. O navegador o envia automaticamente; "
        "não o preencha manualmente."
    ),
    auto_error=False,
)


class AuthCookiesService:
    def __init__(
        self,
        request: Request,
        response: Response,
        settings: AppSettings,
    ) -> None:
        self._request: Request = request
        self._response: Response = response
        self._settings: Settings = settings

    def read_access(self) -> str | None:
        return self._request.cookies.get(ACCESS_COOKIE)

    def read_refresh(self) -> str | None:
        return self._request.cookies.get(REFRESH_COOKIE)

    def set(self, tokens: AuthTokens) -> None:
        auth_tokens = (
            (ACCESS_COOKIE, tokens.access, ACCESS_SECONDS),
            (REFRESH_COOKIE, tokens.refresh, REFRESH_SECONDS),
        )

        for name, token, duration in auth_tokens:
            self._response.set_cookie(
                name,
                token,
                max_age=duration,
                expires=duration,
                path=COOKIE_PATHS[name],
                secure=urlsplit(self._settings.auth_origin).scheme == "https",
                httponly=True,
                samesite="lax",
            )

    def delete(self) -> None:
        for name, path in COOKIE_PATHS.items():
            self._response.delete_cookie(
                name,
                path=path,
                secure=urlsplit(self._settings.auth_origin).scheme == "https",
                httponly=True,
                samesite="lax",
            )
