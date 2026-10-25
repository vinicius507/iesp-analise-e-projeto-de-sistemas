from datetime import datetime
from typing import ClassVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr

NOME_USUARIO_MIN_LENGTH = 3
NOME_USUARIO_MAX_LENGTH = 125
SENHA_MIN_LENGTH = 8
SENHA_MAX_LENGTH = 128

Senha = SecretStr


class Usuario(BaseModel):
    id: UUID
    nome: str
    email: EmailStr
    criado_em: datetime
    atualizado_em: datetime

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


class UsuarioComCredenciais(BaseModel):
    usuario: Usuario
    senha_hash: str = Field(repr=False)

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


class Sessao(BaseModel):
    usuario: Usuario
    emitida_em: datetime
    expira_em: datetime

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)
