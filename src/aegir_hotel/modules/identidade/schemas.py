from collections.abc import Callable
from typing import Annotated, ClassVar, cast

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    StringConstraints,
    ValidationError,
    ValidatorFunctionWrapHandler,
    WrapValidator,
)

from aegir_hotel.core.errors import InvalidInput
from aegir_hotel.modules.identidade.domain import (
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

SENHA_COMPOSITION_RULES: tuple[tuple[str, Callable[[str], bool]], ...] = (
    ("uma letra maiúscula", str.isupper),
    ("uma letra minúscula", str.islower),
    ("um número", str.isdigit),
    (
        "um símbolo",
        lambda char: not (char.isalpha() or char.isdigit() or char.isspace()),
    ),
)


def validate_senha_composition(senha: Senha) -> Senha:
    """Require every character class of the strong senha policy."""
    value = senha.get_secret_value()
    missing = [
        requirement
        for requirement, matches in SENHA_COMPOSITION_RULES
        if not any(matches(char) for char in value)
    ]

    if missing:
        listed = ", ".join(missing[:-1])
        listed = f"{listed} e {missing[-1]}" if listed else missing[-1]
        raise InvalidInput("senha_fraca", f"A senha deve conter ao menos {listed}.")
    return senha


# Length runs before composition because the validator follows Field.
SenhaForte = Annotated[
    Senha,
    Field(
        min_length=SENHA_MIN_LENGTH,
        max_length=SENHA_MAX_LENGTH,
        description=(
            "Senha de 8 a 128 caracteres, com ao menos uma letra maiúscula, uma "
            "letra minúscula, um número e um símbolo (caractere que não seja "
            "letra, número ou espaço)."
        ),
    ),
    AfterValidator(validate_senha_composition),
]


# No composition rule: an account from before the policy still proves its senha.
SenhaAtual = Annotated[
    Senha,
    Field(
        min_length=1,
        max_length=SENHA_MAX_LENGTH,
        description="Senha atual do usuário, de 1 a 128 caracteres.",
    ),
]


def validate_email(value: object, handler: ValidatorFunctionWrapHandler) -> object:
    """Flag format failures raised by EmailStr validation only."""
    try:
        return cast(object, handler(value))
    except ValidationError as exc:
        errors = exc.errors(include_input=False, include_context=False)

        if len(errors) == 1 and errors[0]["type"] == "value_error":
            raise InvalidInput("email_invalid", "Endereço de e-mail inválido.") from exc
        raise


EmailInput = Annotated[EmailStr, WrapValidator(validate_email)]


class CadastroUsuario(BaseModel):
    nome: NomeUsuario
    email: EmailInput
    senha: SenhaForte

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "nome": "Ana Souza",
                    "email": "ana@example.com",
                    "senha": "Senha-de-exemplo1",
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


class SolicitacaoRecuperacaoSenha(BaseModel):
    email: EmailInput

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_schema_extra={"examples": [{"email": "ana@example.com"}]}
    )


class RedefinicaoSenha(BaseModel):
    token: SecretStr = Field(description="Token de recuperação recebido por e-mail.")
    senha: SenhaForte

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "token": "token-recebido-por-e-mail",
                    "senha": "Senha-de-exemplo1",
                }
            ]
        }
    )


class AlteracaoNome(BaseModel):
    nome: NomeUsuario

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_schema_extra={"examples": [{"nome": "Ana Souza"}]}
    )


class TrocaSenha(BaseModel):
    senha_atual: SenhaAtual
    senha_nova: SenhaForte

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "senha_atual": "senha-de-exemplo",
                    "senha_nova": "Senha-de-exemplo1",
                }
            ]
        }
    )


class SolicitacaoAlteracaoEmail(BaseModel):
    email: EmailInput = Field(description="Novo e-mail das credenciais.")
    senha_atual: SenhaAtual

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_schema_extra={
            "examples": [
                {"email": "ana.souza@example.com", "senha_atual": "senha-de-exemplo"}
            ]
        }
    )


class ConfirmacaoEmail(BaseModel):
    token: SecretStr = Field(
        description="Token de confirmação de e-mail recebido no novo e-mail."
    )

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_schema_extra={"examples": [{"token": "token-recebido-por-e-mail"}]}
    )
