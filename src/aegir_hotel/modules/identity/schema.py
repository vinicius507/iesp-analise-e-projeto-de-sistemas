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


def validate_email(value: object, handler: ValidatorFunctionWrapHandler) -> object:
    """Flag format failures raised by EmailStr validation only."""
    try:
        return cast(object, handler(value))
    except ValidationError as exc:
        errors = exc.errors(include_input=False, include_context=False)

        if len(errors) == 1 and errors[0]["type"] == "value_error":
            raise PydanticCustomError(
                "email_invalid",
                "Endereço de e-mail inválido.",
            ) from exc
        raise


EmailInput = Annotated[EmailStr, WrapValidator(validate_email)]


class CadastroUsuario(BaseModel):
    nome: NomeUsuario
    email: EmailInput
    senha: SenhaCadastro


class AutenticacaoUsuario(BaseModel):
    email: EmailInput
    senha: SecretStr


class UsuarioPublico(BaseModel):
    id: UUID
    nome: NomeUsuario
    email: EmailStr
    criado_em: datetime
    atualizado_em: datetime
