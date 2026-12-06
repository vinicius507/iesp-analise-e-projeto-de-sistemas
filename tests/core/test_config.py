import pytest
from pydantic import ValidationError

from aegir_hotel.core.config import Settings


def test_database_url_required(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_environment_overrides_dotenv(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "DATABASE_URL=postgresql+psycopg://local:secret@localhost/local"
    )
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://env:secret@localhost/env")
    settings = Settings(_env_file=env_file)
    assert settings.database_url.path == "/env"
    assert "secret" not in repr(settings)


def test_invalid_driver_hides_input():
    with pytest.raises(ValidationError) as exc:
        Settings(database_url="postgresql://user:secret@localhost/db", _env_file=None)
    assert "secret" not in str(exc.value)


@pytest.mark.parametrize("secret", [None, "short", " " * 32])
def test_jwt_secret_required_and_valid(monkeypatch, secret):
    if secret is None:
        monkeypatch.delenv("JWT_SECRET")
    else:
        monkeypatch.setenv("JWT_SECRET", secret)
    with pytest.raises(ValidationError):
        Settings(
            database_url="postgresql+psycopg://user:secret@localhost/db", _env_file=None
        )


@pytest.mark.parametrize(
    "origin,allow_http",
    [
        ("http://localhost:8000", False),
        ("http://external.example", True),
        ("https://localhost/path", False),
        ("https://user@localhost", False),
        ("https://localhost:invalid", False),
        ("null", False),
    ],
)
def test_invalid_origin(origin, allow_http):
    with pytest.raises(ValidationError):
        Settings(
            database_url="postgresql+psycopg://user:secret@localhost/db",
            auth_origin=origin,
            auth_allow_local_http=allow_http,
            _env_file=None,
        )


def test_dotenv_optional(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:secret@localhost/db")
    assert Settings(_env_file=tmp_path / "missing").database_url.path == "/db"


def test_port_default(monkeypatch):
    monkeypatch.delenv("PORT", raising=False)
    settings = Settings(
        database_url="postgresql+psycopg://user:secret@localhost/db", _env_file=None
    )
    assert settings.port == 8000


@pytest.mark.parametrize("port", ["0", "65536", "abc"])
def test_invalid_port(monkeypatch, port):
    monkeypatch.setenv("PORT", port)
    with pytest.raises(ValidationError):
        Settings(
            database_url="postgresql+psycopg://user:secret@localhost/db", _env_file=None
        )


def test_expiration_interval_default(monkeypatch):
    monkeypatch.delenv("EXPIRATION_INTERVAL_SECONDS", raising=False)
    settings = Settings(
        database_url="postgresql+psycopg://user:secret@localhost/db", _env_file=None
    )
    assert settings.expiration_interval_seconds == 300.0


def test_expiration_interval_accepts_zero(monkeypatch):
    monkeypatch.setenv("EXPIRATION_INTERVAL_SECONDS", "0")
    settings = Settings(
        database_url="postgresql+psycopg://user:secret@localhost/db", _env_file=None
    )
    assert settings.expiration_interval_seconds == 0.0


@pytest.mark.parametrize("interval", ["-1", "-0.1"])
def test_expiration_interval_rejects_negative(monkeypatch, interval):
    monkeypatch.setenv("EXPIRATION_INTERVAL_SECONDS", interval)
    with pytest.raises(ValidationError):
        Settings(
            database_url="postgresql+psycopg://user:secret@localhost/db", _env_file=None
        )
