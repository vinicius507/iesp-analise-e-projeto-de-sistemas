from typing import Annotated, Literal

from pydantic import BaseModel, Field


class HealthOk(BaseModel):
    status: Literal["ok"] = "ok"


class HealthError(BaseModel):
    status: Literal["error"] = "error"
    message: str


HealthResponse = Annotated[HealthOk | HealthError, Field(discriminator="status")]
