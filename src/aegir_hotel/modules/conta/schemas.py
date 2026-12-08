from typing import ClassVar

from pydantic import BaseModel, ConfigDict

from aegir_hotel.modules.identidade.schemas import SenhaAtual


class ExclusaoConta(BaseModel):
    senha_atual: SenhaAtual

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_schema_extra={"examples": [{"senha_atual": "senha-de-exemplo"}]}
    )
