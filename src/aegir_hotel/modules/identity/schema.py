from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, SecretStr

from aegir_hotel.modules.identity.domain import NomeUsuario, SenhaCadastro


class RegistrarUsuario(BaseModel):
    nome: NomeUsuario
    email: EmailStr
    senha: SenhaCadastro


class FazerLogin(BaseModel):
    email: EmailStr
    senha: SecretStr


class UsuarioPublico(BaseModel):
    id: UUID
    nome: NomeUsuario
    email: EmailStr
    criado_em: datetime
    atualizado_em: datetime
