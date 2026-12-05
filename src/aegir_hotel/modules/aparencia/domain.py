from datetime import datetime
from enum import StrEnum
from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field

FRASE_MAX_LENGTH = 80


class TipoImagem(StrEnum):
    FOTO_PERFIL = "FOTO_PERFIL"
    CAPA = "CAPA"


# Lado maior da imagem enviada, em pixels, depois de regravada.
LADO_MAXIMO = {TipoImagem.FOTO_PERFIL: 320, TipoImagem.CAPA: 960}

# Tamanho máximo, em bytes, do corpo recebido e da imagem regravada.
TAMANHO_MAXIMO = {TipoImagem.FOTO_PERFIL: 100 * 1024, TipoImagem.CAPA: 300 * 1024}


class ImagemEscolhida(BaseModel):
    imagem_pronta: str | None = Field(
        description="Código da imagem pronta; nulo quando a imagem foi enviada."
    )
    enviada_em: datetime | None = Field(
        description=(
            "Instante do envio da imagem; nulo para imagem pronta. Muda a cada "
            "envio e serve para renovar a cópia em cache."
        )
    )

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)


class Aparencia(BaseModel):
    foto_perfil: ImagemEscolhida | None = Field(
        description="Foto de perfil escolhida; nula quando vale o padrão do site."
    )
    capa: ImagemEscolhida | None = Field(
        description="Capa escolhida; nula quando vale o padrão do site."
    )
    frase: str | None = Field(
        description=f"Frase do usuário, de até {FRASE_MAX_LENGTH} caracteres."
    )

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)
