from collections.abc import Mapping

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from aegir_hotel.core.errors import DomainError


def register_domain_handlers(
    app: FastAPI,
    statuses: Mapping[type[DomainError], int],
) -> None:
    """Registra apenas traduções explícitas; falhas não mapeadas propagam."""
    mapping = dict(statuses)

    async def handle_domain_error(_request: Request, exc: Exception) -> JSONResponse:
        if not isinstance(exc, DomainError) or type(exc) not in mapping:
            raise exc
        return JSONResponse({"detail": str(exc)}, status_code=mapping[type(exc)])

    app.add_exception_handler(DomainError, handle_domain_error)
