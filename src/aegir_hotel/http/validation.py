from collections.abc import Mapping
from typing import NotRequired, TypedDict, cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ValidationErrorDetail(BaseModel):
    loc: list[str | int]
    type: str
    msg: str


class ValidationErrorResponse(BaseModel):
    detail: list[ValidationErrorDetail]


class _InputError(TypedDict):
    loc: tuple[str | int, ...]
    type: str
    ctx: NotRequired[Mapping[str, object]]


MESSAGES = {
    "missing": "Campo obrigatório.",
    "string_type": "Deve ser um texto.",
    "email_invalid": "Endereço de e-mail inválido.",
    "json_invalid": "JSON inválido.",
    "model_attributes_type": "O corpo deve ser um objeto JSON.",
}
LIMITS = {
    "string_too_short": ("min_length", "Deve conter pelo menos {limit} caracteres."),
    "string_too_long": ("max_length", "Deve conter no máximo {limit} caracteres."),
    "too_short": ("min_length", "Deve conter pelo menos {limit} caracteres."),
    "too_long": ("max_length", "Deve conter no máximo {limit} caracteres."),
}
SENHA_REQUIREMENTS = {
    "uppercase": "uma letra maiúscula",
    "lowercase": "uma letra minúscula",
    "digit": "um número",
    "symbol": "um símbolo",
}
FALLBACK = "Valor inválido."


def _senha_fraca_message(context: Mapping[str, object]) -> str:
    missing = context.get("missing")

    if not isinstance(missing, tuple | list) or not missing:
        return FALLBACK

    codes = cast(tuple[object, ...] | list[object], missing)

    if len(set(codes)) != len(codes) or not all(
        code in SENHA_REQUIREMENTS for code in codes
    ):
        return FALLBACK

    requirements = [SENHA_REQUIREMENTS[cast(str, code)] for code in codes]
    listed = ", ".join(requirements[:-1])
    listed = f"{listed} e {requirements[-1]}" if listed else requirements[-1]
    return f"A senha deve conter ao menos {listed}."


def _message(error: _InputError) -> str:
    code = error["type"]

    if code in MESSAGES:
        return MESSAGES[code]

    context = error.get("ctx", {})

    if code == "senha_fraca":
        return _senha_fraca_message(context)

    if code not in LIMITS:
        return FALLBACK

    if code in {"too_short", "too_long"} and context.get("field_type") != "Value":
        return FALLBACK

    parameter, template = LIMITS[code]
    limit = context.get(parameter)

    if type(limit) is not int or limit < 0:
        return FALLBACK
    return template.format(limit=limit)


def register_validation_handler(app: FastAPI) -> None:
    async def handle(_: Request, exc: Exception) -> JSONResponse:
        if not isinstance(exc, RequestValidationError):
            raise exc

        errors = cast(list[_InputError], exc.errors())
        response = ValidationErrorResponse(
            detail=[
                ValidationErrorDetail(
                    loc=list(error["loc"]),
                    type=error["type"],
                    msg=_message(error),
                )
                for error in errors
            ]
        )
        return JSONResponse(response.model_dump(), status_code=422)

    app.add_exception_handler(RequestValidationError, handle)
