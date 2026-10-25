from collections.abc import Mapping
from typing import NotRequired, TypedDict, cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from aegir_hotel.core.errors import InvalidInput


class ValidationErrorDetail(BaseModel):
    loc: list[str | int]
    type: str
    msg: str


class ValidationErrorResponse(BaseModel):
    detail: list[ValidationErrorDetail]


class _InputError(TypedDict):
    loc: tuple[str | int, ...]
    type: str
    msg: str
    ctx: NotRequired[Mapping[str, object]]


MESSAGES = {
    "missing": "Campo obrigatório.",
    "string_type": "Deve ser um texto.",
    "json_invalid": "JSON inválido.",
    "model_attributes_type": "O corpo deve ser um objeto JSON.",
}
LIMITS = {
    "string_too_short": ("min_length", "Deve conter pelo menos {limit} caracteres."),
    "string_too_long": ("max_length", "Deve conter no máximo {limit} caracteres."),
    "too_short": ("min_length", "Deve conter pelo menos {limit} caracteres."),
    "too_long": ("max_length", "Deve conter no máximo {limit} caracteres."),
}
FALLBACK = "Valor inválido."


def _message(error: _InputError) -> str:
    code = error["type"]

    if code in MESSAGES:
        return MESSAGES[code]

    if code not in LIMITS:
        return FALLBACK

    context = error.get("ctx", {})

    if code in {"too_short", "too_long"} and context.get("field_type") != "Value":
        return FALLBACK

    parameter, template = LIMITS[code]
    limit = context.get(parameter)

    if type(limit) is not int or limit < 0:
        return FALLBACK
    return template.format(limit=limit)


def _detail(error: _InputError) -> ValidationErrorDetail:
    loc = list(error["loc"])
    failure = error.get("ctx", {}).get("error")

    # Only the application's own failures keep their type and message; any
    # other error, including PydanticCustomError, goes through the catalog.
    if error["type"] == "value_error" and isinstance(failure, InvalidInput):
        return ValidationErrorDetail(loc=loc, type=failure.code, msg=str(failure))
    return ValidationErrorDetail(loc=loc, type=error["type"], msg=_message(error))


def register_validation_handler(app: FastAPI) -> None:
    async def handle(_: Request, exc: Exception) -> JSONResponse:
        if not isinstance(exc, RequestValidationError):
            raise exc

        errors = cast(list[_InputError], exc.errors())
        response = ValidationErrorResponse(detail=[_detail(error) for error in errors])
        return JSONResponse(response.model_dump(), status_code=422)

    app.add_exception_handler(RequestValidationError, handle)
