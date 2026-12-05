from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class ConfirmacaoPix(BaseModel):
    token: SecretStr = Field(description="Token do link do pagamento PIX.")

    model_config: ClassVar[ConfigDict] = ConfigDict(
        json_schema_extra={"examples": [{"token": "token-do-link-do-pix"}]}
    )
