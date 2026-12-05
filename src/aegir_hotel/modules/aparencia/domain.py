from datetime import datetime
from enum import StrEnum
from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field

FRASE_MAX_LENGTH = 80


class TipoImagem(StrEnum):
    AVATAR = "AVATAR"
    CAPA = "CAPA"


# Longest side of an imagem enviada, in pixels, after it is reencoded.
MAX_SIDE_PX = {TipoImagem.AVATAR: 320, TipoImagem.CAPA: 960}

# Largest body received, and largest reencoded image, in bytes.
MAX_SIZE_BYTES = {TipoImagem.AVATAR: 100 * 1024, TipoImagem.CAPA: 300 * 1024}

# Checked before decoding: an image small in bytes can be huge in memory.
MAX_DECODED_SIDE_PX = 4096
MAX_PIXELS = MAX_DECODED_SIDE_PX * MAX_DECODED_SIDE_PX

# The size limits as the error messages state them.
SIZE_LIMITS = (
    f"{MAX_SIZE_BYTES[TipoImagem.AVATAR] // 1024} KB no avatar e "
    f"{MAX_SIZE_BYTES[TipoImagem.CAPA] // 1024} KB na capa"
)


class ImagemPronta(BaseModel):
    codigo: str = Field(description="Código da imagem pronta.")

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


class ImagemEnviada(BaseModel):
    enviada_em: datetime = Field(
        description=(
            "Instante do envio da imagem. Muda a cada envio e serve para renovar a "
            "cópia em cache."
        )
    )

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


class Aparencia(BaseModel):
    avatar: ImagemPronta | ImagemEnviada | None = Field(
        description=(
            "Avatar escolhido: uma imagem pronta ou uma imagem enviada. Nulo quando "
            "vale o padrão do site."
        )
    )
    capa: ImagemPronta | ImagemEnviada | None = Field(
        description=(
            "Capa escolhida: uma imagem pronta ou uma imagem enviada. Nula quando "
            "vale o padrão do site."
        )
    )
    frase: str | None = Field(
        description=f"Frase do usuário, de até {FRASE_MAX_LENGTH} caracteres."
    )

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)
