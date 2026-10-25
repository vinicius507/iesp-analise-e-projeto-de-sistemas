from typing import Annotated, ClassVar, Protocol, cast
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, Request
from pydantic import Field, PostgresDsn, SecretStr, field_validator, model_validator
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
    port: int = Field(default=8000, ge=1, le=65535)

    jwt_secret: SecretStr = Field(default=..., min_length=32, repr=False)
    auth_origin: str = Field(default=...)
    auth_allow_local_http: bool = False

    @field_validator("jwt_secret")
    @classmethod
    def validate_secret(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value().strip()) < 32:
            raise ValueError("JWT_SECRET must have at least 32 non-blank characters.")
        return value

    @model_validator(mode="after")
    def validate_origin(self) -> Settings:
        url = urlsplit(self.auth_origin)
        if (
            url.scheme not in {"http", "https"}
            or not url.hostname
            or url.username is not None
            or url.password is not None
            or url.path
            or url.query
            or url.fragment
        ):
            raise ValueError("AUTH_ORIGIN must contain only scheme, host and port.")
        # Reading the port also rejects invalid values.
        _ = url.port
        if url.scheme == "http" and not (
            self.auth_allow_local_http
            and url.hostname in {"localhost", "127.0.0.1", "::1"}
        ):
            raise ValueError(
                "HTTP requires a local origin and AUTH_ALLOW_LOCAL_HTTP=true."
            )
        return self

    @field_validator("database_url")
    @classmethod
    def validate_driver(cls, value: PostgresDsn) -> PostgresDsn:
        if value.scheme != "postgresql+psycopg":
            raise ValueError("DATABASE_URL must use postgresql+psycopg.")
        return value


class SettingsState(Protocol):
    settings: Settings


def get_settings(request: Request) -> Settings:
    app = cast(FastAPI, request.scope["app"])
    state = cast(SettingsState, cast(object, app.state))
    return state.settings


AppSettings = Annotated[Settings, Depends(get_settings)]
