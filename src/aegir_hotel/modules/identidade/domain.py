from datetime import datetime
from enum import StrEnum
from typing import ClassVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr

NOME_USUARIO_MIN_LENGTH = 3
NOME_USUARIO_MAX_LENGTH = 125
SENHA_MIN_LENGTH = 8
SENHA_MAX_LENGTH = 128

Senha = SecretStr


class Perfil(StrEnum):
    CLIENTE = "CLIENTE"
    RECEPCIONISTA = "RECEPCIONISTA"


class Usuario(BaseModel):
    id: UUID = Field(description="Identificador do usuário.")
    nome: str = Field(description="Nome do usuário.")
    email: EmailStr = Field(description="E-mail das credenciais, em minúsculas.")
    perfil: Perfil = Field(description="Perfil do usuário no hotel.")
    criado_em: datetime = Field(description="Instante do cadastro.")
    atualizado_em: datetime = Field(
        description="Instante da última alteração dos dados do usuário."
    )

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


class UsuarioComCredenciais(BaseModel):
    usuario: Usuario
    senha_hash: str = Field(repr=False)
    senha_alterada_em: datetime

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


class Sessao(BaseModel):
    usuario: Usuario = Field(
        description="Usuário da sessão, com os dados do momento da emissão."
    )
    emitida_em: datetime = Field(description="Instante da emissão da sessão.")
    expira_em: datetime = Field(
        description="Fim da validade da sessão; renove-a antes desse instante."
    )

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)
