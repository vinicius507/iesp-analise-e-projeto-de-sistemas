from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import ClassVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, computed_field


class StatusReserva(StrEnum):
    PENDENTE = "PENDENTE"
    CONFIRMADA = "CONFIRMADA"
    CANCELADA = "CANCELADA"
    CHECK_IN_REALIZADO = "CHECK_IN_REALIZADO"
    CHECK_OUT_REALIZADO = "CHECK_OUT_REALIZADO"


class TipoAcomodacaoReservado(BaseModel):
    codigo: str = Field(description="Código do tipo de acomodação reservado.")
    nome: str = Field(description="Nome do tipo de acomodação reservado.")
    foto_url: str = Field(description="Endereço da foto do tipo de acomodação.")

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


class Reserva(BaseModel):
    id: UUID = Field(description="Identificador da reserva.")
    status: StatusReserva = Field(description="Status da reserva.")
    data_check_in: date = Field(description="Data de entrada, a primeira noite.")
    data_check_out: date = Field(description="Data de saída, que não conta como noite.")
    quantidade_hospedes: int = Field(
        description="Número de pessoas que ocupam a acomodação durante a estadia."
    )
    diaria_contratada: Decimal = Field(
        description=(
            "Preço por noite acordado na reserva, em reais, como string decimal "
            "com 2 casas."
        )
    )
    tipo_acomodacao: TipoAcomodacaoReservado = Field(
        description="Tipo da acomodação reservada."
    )

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    @computed_field(
        description=(
            "Valor da estadia: noites vezes a diária contratada, em reais, como "
            "string decimal com 2 casas."
        )
    )
    @property
    def valor_total(self) -> Decimal:
        noites = (self.data_check_out - self.data_check_in).days
        return self.diaria_contratada * noites
