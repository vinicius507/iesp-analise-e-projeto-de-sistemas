from urllib.parse import urlsplit

from fastapi import Request

from aegir_hotel.core.config import AppSettings
from aegir_hotel.http.errors import handles_exception

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
CSRF_HEADER_NAME = "X-CSRF-Protection"
CSRF_HEADER = {
    "name": CSRF_HEADER_NAME,
    "in": "header",
    "required": True,
    "description": "Proteção contra CSRF. Envie sempre o valor `1`.",
    "schema": {"type": "string", "enum": ["1"], "default": "1"},
}


class InvalidCsrfError(Exception):
    def __init__(self) -> None:
        super().__init__("Verificação CSRF inválida.")


def parse_origin(value: str, *, referer: bool = False) -> tuple[str, str, int]:
    url = urlsplit(value)

    if (
        url.scheme not in {"http", "https"}
        or not url.hostname
        or url.username is not None
        or url.password is not None
        or (not referer and (url.path or url.query or url.fragment))
    ):
        raise ValueError("Invalid origin.")

    port = url.port

    if port is None:
        port = 443 if url.scheme == "https" else 80
    return url.scheme, url.hostname, port


@handles_exception(InvalidCsrfError, status_code=403)
def require_csrf(request: Request, settings: AppSettings) -> None:
    if request.method in SAFE_METHODS:
        return

    try:
        origin = request.headers.get("origin")
        referer = request.headers.get("referer")

        if request.headers.get(CSRF_HEADER_NAME) != "1":
            raise ValueError
        if origin is not None:
            received = parse_origin(origin)
        elif referer is not None:
            received = parse_origin(referer, referer=True)
        else:
            raise ValueError
        if received != parse_origin(settings.auth_origin):
            raise ValueError
    except ValueError as exc:
        raise InvalidCsrfError from exc
