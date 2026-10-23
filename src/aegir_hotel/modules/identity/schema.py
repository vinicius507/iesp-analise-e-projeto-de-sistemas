from datetime import datetime
from typing import Annotated, cast
from uuid import UUID

from pydantic import (
    BaseModel,
    EmailStr,
    SecretStr,
    ValidationError,
    ValidatorFunctionWrapHandler,
    WrapValidator,
)
from pydantic_core import PydanticCustomError

from aegir_hotel.modules.identity.domain import NomeUsuario, SenhaCadastro


def validar_email(valor: object, handler: ValidatorFunctionWrapHandler) -> object:
    """Identifica falhas de formato exclusivamente na validação de EmailStr."""
    try:
        return cast(object, handler(valor))
    except ValidationError as exc:
        erros = exc.errors(include_input=False, include_context=False)

        if len(erros) == 1 and erros[0]["type"] == "value_error":
            raise PydanticCustomError(
                "email_invalid",
                "Endereço de e-mail inválido.",
            ) from exc
        raise


EmailEntrada = Annotated[EmailStr, WrapValidator(validar_email)]


class RegistrarUsuario(BaseModel):
    nome: NomeUsuario
    email: EmailEntrada
    senha: SenhaCadastro


class FazerLogin(BaseModel):
    email: EmailEntrada
    senha: SecretStr


class UsuarioPublico(BaseModel):
    id: UUID
    nome: NomeUsuario
    email: EmailStr
    criado_em: datetime
    atualizado_em: datetime
