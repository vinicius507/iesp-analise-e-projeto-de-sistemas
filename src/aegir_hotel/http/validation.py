from collections.abc import Mapping
from typing import NotRequired, TypedDict, cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ErroValidacao(BaseModel):
    loc: list[str | int]
    type: str
    msg: str


class RespostaValidacao(BaseModel):
    detail: list[ErroValidacao]


class _ErroEntrada(TypedDict):
    loc: tuple[str | int, ...]
    type: str
    ctx: NotRequired[Mapping[str, object]]


MENSAGENS = {
    "missing": "Campo obrigatório.",
    "string_type": "Deve ser um texto.",
    "email_invalid": "Endereço de e-mail inválido.",
    "json_invalid": "JSON inválido.",
    "model_attributes_type": "O corpo deve ser um objeto JSON.",
}
LIMITES = {
    "string_too_short": ("min_length", "Deve conter pelo menos {limite} caracteres."),
    "string_too_long": ("max_length", "Deve conter no máximo {limite} caracteres."),
    "too_short": ("min_length", "Deve conter pelo menos {limite} caracteres."),
    "too_long": ("max_length", "Deve conter no máximo {limite} caracteres."),
}
FALLBACK = "Valor inválido."


def _mensagem(erro: _ErroEntrada) -> str:
    codigo = erro["type"]

    if codigo in MENSAGENS:
        return MENSAGENS[codigo]

    if codigo not in LIMITES:
        return FALLBACK

    contexto = erro.get("ctx", {})

    if codigo in {"too_short", "too_long"} and contexto.get("field_type") != "Value":
        return FALLBACK

    parametro, modelo = LIMITES[codigo]
    limite = contexto.get(parametro)

    if type(limite) is not int or limite < 0:
        return FALLBACK
    return modelo.format(limite=limite)


def register_validation_handler(app: FastAPI) -> None:
    async def handle_validation_error(
        _request: Request,
        exc: Exception,
    ) -> JSONResponse:
        if not isinstance(exc, RequestValidationError):
            raise exc
        erros = cast(list[_ErroEntrada], exc.errors())
        resposta = RespostaValidacao(
            detail=[
                ErroValidacao(
                    loc=list(erro["loc"]),
                    type=erro["type"],
                    msg=_mensagem(erro),
                )
                for erro in erros
            ]
        )
        return JSONResponse(resposta.model_dump(), status_code=422)

    app.add_exception_handler(RequestValidationError, handle_validation_error)
