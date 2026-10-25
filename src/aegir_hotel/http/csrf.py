from urllib.parse import urlsplit

from fastapi import HTTPException, Request

from aegir_hotel.core.config import AppSettings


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


def require_csrf(request: Request, settings: AppSettings) -> None:
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return

    try:
        origin = request.headers.get("origin")
        referer = request.headers.get("referer")

        if request.headers.get("x-csrf-protection") != "1":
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
        raise HTTPException(403, "Verificação CSRF inválida.") from exc
