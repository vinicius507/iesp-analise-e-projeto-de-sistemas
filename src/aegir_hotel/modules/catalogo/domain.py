from decimal import Decimal
from typing import ClassVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class FotoAcomodacao(BaseModel):
    url: str = Field(description="Endereço da foto.")
    ordem: int = Field(description="Posição da foto na apresentação, a partir de 0.")

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


class Amenidade(BaseModel):
    codigo: str = Field(description="Identificador estável da amenidade.")
    nome: str = Field(description="Nome da amenidade.")
    descricao: str = Field(description="Descrição da amenidade.")

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


class TipoAcomodacao(BaseModel):
    id: UUID = Field(description="Identificador do tipo de acomodação.")
    codigo: str = Field(
        description=(
            "Código do tipo de acomodação: identificador estável, em minúsculas, "
            "números e hífen, que não muda depois de criado."
        )
    )
    nome: str = Field(description="Nome do tipo de acomodação.")
    descricao: str = Field(description="Descrição do tipo de acomodação.")
    capacidade: int = Field(description="Número máximo de hóspedes.")
    diaria_catalogo: Decimal = Field(
        description="Diária de catálogo em reais, como string decimal com 2 casas."
    )
    fotos: tuple[FotoAcomodacao, ...] = Field(
        description="Fotos do tipo de acomodação, por ordem."
    )
    amenidades: tuple[Amenidade, ...] = Field(
        description="Amenidades oferecidas, por nome."
    )

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)
