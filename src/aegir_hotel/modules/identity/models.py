from datetime import UTC, datetime
from typing import ClassVar
from uuid import UUID, uuid7

from sqlalchemy import DateTime, Index, column, func
from sqlmodel import Field

from aegir_hotel.core.database import Base
from aegir_hotel.modules.identity.domain import NOME_USUARIO_MAX_LENGTH


class UsuarioEntity(Base, table=True):
    id: UUID = Field(primary_key=True, default_factory=uuid7)
    nome: str = Field(max_length=NOME_USUARIO_MAX_LENGTH, nullable=False)
    email: str = Field(nullable=False)
    senha_hash: str = Field(nullable=False, repr=False)
    criado_em: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_type=DateTime(timezone=True),
        nullable=False,
    )
    atualizado_em: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_type=DateTime(timezone=True),
        nullable=False,
        sa_column_kwargs={"onupdate": lambda: datetime.now(UTC)},
    )

    __tablename__: ClassVar[str] = "usuarios"  # pyright: ignore[reportIncompatibleVariableOverride]
    __table_args__: ClassVar[tuple[Index, ...]] = (
        Index(
            "uq_usuarios_email_normalizado",
            func.lower(column("email")),
            unique=True,
        ),
    )
