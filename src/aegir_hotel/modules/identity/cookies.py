from urllib.parse import urlsplit

from fastapi import Request, Response

from aegir_hotel.core.config import AppSettings, Settings
from aegir_hotel.security.tokens import ACCESS_SECONDS, REFRESH_SECONDS

COOKIE_PATH = "/api/auth"
ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "refresh_token"


class AuthCookies:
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

    def set(self, access: str, refresh: str) -> None:
        for name, token, duration in (
            (ACCESS_COOKIE, access, ACCESS_SECONDS),
            (REFRESH_COOKIE, refresh, REFRESH_SECONDS),
        ):
            self._response.set_cookie(
                name,
                token,
                max_age=duration,
                expires=duration,
                path=COOKIE_PATH,
                secure=urlsplit(self._settings.auth_origin).scheme == "https",
                httponly=True,
                samesite="lax",
            )

    def delete(self) -> None:
        for name in (ACCESS_COOKIE, REFRESH_COOKIE):
            self._response.delete_cookie(
                name,
                path=COOKIE_PATH,
                secure=urlsplit(self._settings.auth_origin).scheme == "https",
                httponly=True,
                samesite="lax",
            )
