from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    StringConstraints,
)

NOME_USUARIO_MIN_LENGTH = 3
NOME_USUARIO_MAX_LENGTH = 125
SENHA_MIN_LENGTH = 8
SENHA_MAX_LENGTH = 128

NomeUsuario = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=NOME_USUARIO_MIN_LENGTH,
        max_length=NOME_USUARIO_MAX_LENGTH,
    ),
]

Senha = SecretStr

SenhaCadastro = Annotated[
    Senha,
    Field(
        min_length=SENHA_MIN_LENGTH,
        max_length=SENHA_MAX_LENGTH,
        description="Senha de 8 a 128 caracteres, sem restrições de composição.",
    ),
]


class CredenciaisUsuario(BaseModel):
    usuario_id: UUID
    nome: str
    email: EmailStr
    senha_hash: str = Field(repr=False)

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


class UsuarioAutenticado(BaseModel):
    id: UUID
    nome: str
    email: EmailStr

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


class IdentificacaoUsuario(BaseModel):
    id: UUID
    nome: NomeUsuario
    email: EmailStr
    criado_em: datetime
    atualizado_em: datetime

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)
