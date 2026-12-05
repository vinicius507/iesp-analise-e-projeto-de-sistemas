from typing import Annotated, ClassVar

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from aegir_hotel.core.errors import InvalidInput
from aegir_hotel.modules.aparencia.domain import FRASE_MAX_LENGTH


def validate_frase(value: str | None) -> str | None:
    if value is None:
        return None
    frase = value.strip()
    if len(frase) > FRASE_MAX_LENGTH:
        raise InvalidInput(
            "frase_longa", f"A frase deve ter até {FRASE_MAX_LENGTH} caracteres."
        )
    # An empty frase is no frase: it goes back to the default.
    return frase or None


class AlteracaoAparencia(BaseModel):
    """Only the fields sent change; `null` goes back to the default of the site."""

    foto_perfil: str | None = Field(
        default=None,
        description=(
            "Código da imagem pronta para a foto de perfil; `null` volta ao padrão "
            "e apaga a imagem enviada."
        ),
    )
    capa: str | None = Field(
        default=None,
        description=(
            "Código da imagem pronta para a capa; `null` volta ao padrão e apaga a "
            "imagem enviada."
        ),
    )
    frase: Annotated[
        str | None,
        Field(
            description=(
                f"Frase do usuário, de até {FRASE_MAX_LENGTH} caracteres, sem os "
                "espaços das pontas; vazia ou `null` apaga a frase."
            )
        ),
        AfterValidator(validate_frase),
    ] = None

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "foto_perfil": "serpent",
                    "capa": None,
                    "frase": "De volta a Milos todo verão.",
                }
            ]
        }
    )
