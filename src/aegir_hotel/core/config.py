from typing import Annotated, ClassVar, Protocol, cast

from fastapi import Depends, FastAPI, Request
from pydantic import Field, PostgresDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    database_url: PostgresDsn = Field(default=..., repr=False)
    health_timeout_seconds: float = Field(default=3.0, gt=0, le=30)

    @field_validator("database_url")
    @classmethod
    def validate_driver(cls, value: PostgresDsn) -> PostgresDsn:
        if value.scheme != "postgresql+psycopg":
            raise ValueError("DATABASE_URL deve usar postgresql+psycopg.")
        return value


class SettingsState(Protocol):
    settings: Settings


def get_settings(request: Request) -> Settings:
    app = cast(FastAPI, request.scope["app"])
    state = cast(SettingsState, cast(object, app.state))
    return state.settings


AppSettings = Annotated[Settings, Depends(get_settings)]
