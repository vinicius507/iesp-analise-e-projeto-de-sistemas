from datetime import date, datetime
from typing import Annotated, ClassVar
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
)

from aegir_hotel.core.errors import InvalidInput
from aegir_hotel.modules.reservas.domain import Reserva

HOTEL_TIMEZONE = ZoneInfo("America/Bahia")


def today() -> date:
    """Today at the hotel."""

    return datetime.now(HOTEL_TIMEZONE).date()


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
