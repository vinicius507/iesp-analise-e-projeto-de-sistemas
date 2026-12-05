from datetime import date
from typing import Annotated, ClassVar
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
)

from aegir_hotel.core.errors import InvalidInput
from aegir_hotel.modules.reservas.domain import Reserva, today

# Longest period of a consulta de disponibilidade, in days from inicio to fim.
JANELA_DISPONIBILIDADE = 366


def validate_check_in(value: date) -> date:
    if value < today():
        raise InvalidInput(
            "check_in_passado", "A data de check-in deve ser hoje ou depois."
        )
    return value


def validate_quantidade_hospedes(value: int) -> int:
    if value <= 0:
        raise InvalidInput(
            "quantidade_hospedes_invalida",
            "A quantidade de hóspedes deve ser maior que zero.",
        )
    return value


class SolicitacaoReserva(BaseModel):
    codigo: str = Field(description="Código do tipo de acomodação desejado.")
    data_check_in: Annotated[
        date,
        Field(description="Data de entrada, hoje ou depois, no fuso do hotel."),
        AfterValidator(validate_check_in),
    ]
    data_check_out: date = Field(description="Data de saída, depois do check-in.")
    quantidade_hospedes: Annotated[
        int,
        Field(strict=True, description="Número de hóspedes, até a capacidade do tipo."),
        AfterValidator(validate_quantidade_hospedes),
    ]

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "codigo": "suite-falesia",
                    "data_check_in": "2026-12-20",
                    "data_check_out": "2026-12-24",
                    "quantidade_hospedes": 2,
                }
            ]
        }
    )

    @field_validator("data_check_out")
    @classmethod
    def validate_check_out(cls, value: date, info: ValidationInfo) -> date:
        check_in = info.data.get("data_check_in")

        if isinstance(check_in, date) and value <= check_in:
            raise InvalidInput(
                "periodo_invalido",
                "A data de check-out deve ser depois da data de check-in.",
            )
        return value


class ReservasPage(BaseModel):
    itens: list[Reserva] = Field(
        description="Reservas da página, da mais recente para a mais antiga."
    )
    proximo_cursor: UUID | None = Field(
        description=(
            "Identificador da última reserva da página, para pedir a próxima; "
            "nulo quando não há mais reservas."
        )
    )


def validate_inicio(value: date) -> date:
    if value < today():
        raise InvalidInput(
            "check_in_passado", "A data de início deve ser hoje ou depois."
        )
    return value


class ConsultaDisponibilidade(BaseModel):
    tipo: str = Field(description="Código do tipo de acomodação.")
    inicio: Annotated[
        date,
        Field(
            description=(
                "Primeira data de check-in consultada, hoje ou depois, no fuso do "
                "hotel."
            )
        ),
        AfterValidator(validate_inicio),
    ]
    fim: date = Field(
        description=(
            "Fim do período, depois do início e até 366 dias depois dele. A última "
            "data de check-in consultada é o dia anterior."
        )
    )

    @field_validator("fim")
    @classmethod
    def validate_fim(cls, value: date, info: ValidationInfo) -> date:
        inicio = info.data.get("inicio")

        if not isinstance(inicio, date):
            return value
        if value <= inicio:
            raise InvalidInput(
                "periodo_invalido",
                "A data de fim deve ser depois da data de início.",
            )
        if (value - inicio).days > JANELA_DISPONIBILIDADE:
            raise InvalidInput(
                "janela_excedida", "O período da consulta deve ter até 366 dias."
            )
        return value


class CheckInDisponivel(BaseModel):
    data: date = Field(description="Data de check-in possível.")
    check_out_maximo: date = Field(
        description=(
            "Data de check-out mais distante a partir deste check-in, até o fim do "
            "período consultado."
        )
    )


class Disponibilidade(BaseModel):
    tipo: str = Field(description="Código do tipo de acomodação consultado.")
    inicio: date = Field(description="Primeira data de check-in consultada.")
    fim: date = Field(description="Fim do período consultado.")
    check_ins: list[CheckInDisponivel] = Field(
        description=(
            "Datas de check-in com ao menos uma acomodação livre na noite, em "
            "ordem crescente."
        )
    )
