from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field


class StatusCobranca(StrEnum):
    AGUARDANDO = "AGUARDANDO"
    PAGA = "PAGA"
    CANCELADA = "CANCELADA"
    REEMBOLSADA = "REEMBOLSADA"


class StatusPagamentoPix(StrEnum):
    PENDENTE = "PENDENTE"
    CONFIRMADO = "CONFIRMADO"
    EXPIRADO = "EXPIRADO"
    CANCELADO = "CANCELADO"


class PagamentoPix(BaseModel):
    link: str = Field(
        description=(
            "Link da página de confirmação do pagamento, com o token que serve de "
            "credencial."
        )
    )
    qr_code: str = Field(
        description="QR code do link, como imagem SVG em uma data URI."
    )
    valor: Decimal = Field(
        description=(
            "Valor da cobrança, o valor total da reserva, em reais, como string "
            "decimal com 2 casas."
        )
    )
    expira_em: datetime = Field(
        description="Instante em que o token do link deixa de valer."
    )

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)
