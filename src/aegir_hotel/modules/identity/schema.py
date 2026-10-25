from typing import Annotated, ClassVar, cast

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    ValidationError,
    ValidatorFunctionWrapHandler,
    WrapValidator,
)
from pydantic_core import PydanticCustomError

from aegir_hotel.modules.identity.domain import (
    NOME_USUARIO_MAX_LENGTH,
    NOME_USUARIO_MIN_LENGTH,
    SENHA_MAX_LENGTH,
    SENHA_MIN_LENGTH,
    Senha,
)

NomeUsuario = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=NOME_USUARIO_MIN_LENGTH,
        max_length=NOME_USUARIO_MAX_LENGTH,
    ),
]

SenhaCadastro = Annotated[
    Senha,
    Field(
        min_length=SENHA_MIN_LENGTH,
        max_length=SENHA_MAX_LENGTH,
        description="Senha de 8 a 128 caracteres, sem restrições de composição.",
    ),
]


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

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "nome": "Ana Souza",
                    "email": "ana@example.com",
                    "senha": "senha-de-exemplo",
                }
            ]
        }
    )


class AutenticacaoUsuario(BaseModel):
    email: EmailInput
    senha: Senha

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_schema_extra={
            "examples": [{"email": "ana@example.com", "senha": "senha-de-exemplo"}]
        }
    )
