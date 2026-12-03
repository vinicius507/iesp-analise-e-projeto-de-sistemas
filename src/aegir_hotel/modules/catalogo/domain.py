from decimal import Decimal
from typing import ClassVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Amenidade(BaseModel):
    nome: str = Field(description="Nome da amenidade.")
    codigo: str = Field(description="Identificador estável da amenidade.")
    descricao: str = Field(description="Descrição da amenidade.")

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


class Acomodacao(BaseModel):
    id: UUID = Field(description="Identificador da acomodação.")
    numero: str = Field(description="Número da acomodação no hotel.")

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


class TipoAcomodacao(BaseModel):
    id: UUID = Field(description="Identificador do tipo de acomodação.")
    nome: str = Field(description="Nome do tipo de acomodação.")
    codigo: str = Field(
        description=(
            "Código do tipo de acomodação: identificador estável, em minúsculas, "
            "números e hífen, que não muda depois de criado."
        )
    )
    descricao: str = Field(description="Descrição do tipo de acomodação.")
    capacidade: int = Field(description="Número máximo de hóspedes.")
    diaria_catalogo: Decimal = Field(
        description="Diária de catálogo em reais, como string decimal com 2 casas."
    )
    foto_url: str = Field(description="Endereço da foto do tipo de acomodação.")
    amenidades: tuple[Amenidade, ...] = Field(
        description="Amenidades oferecidas, por nome."
    )

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)
