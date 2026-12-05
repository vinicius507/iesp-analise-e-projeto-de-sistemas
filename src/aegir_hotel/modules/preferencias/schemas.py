from typing import ClassVar

from pydantic import ConfigDict

from aegir_hotel.modules.preferencias.domain import Preferencias


class AlteracaoPreferencias(Preferencias):
    """The same fields as the preferências; only the ones sent change."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        frozen=True,
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "tema": "dark",
                    "fonte": "easy",
                    "alto_contraste": True,
                    "cursor": None,
                }
            ]
        },
    )
