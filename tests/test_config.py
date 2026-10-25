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


@pytest.mark.parametrize("secret", [None, "curto", " " * 32])
def test_jwt_secret_obrigatorio_e_valido(monkeypatch, secret):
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
        ("http://externo.example", True),
        ("https://localhost/caminho", False),
        ("https://usuario@localhost", False),
        ("https://localhost:invalida", False),
        ("null", False),
    ],
)
def test_origem_invalida(origin, allow_http):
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


def test_porta_padrao(monkeypatch):
    monkeypatch.delenv("PORT", raising=False)
    settings = Settings(
        database_url="postgresql+psycopg://user:secret@localhost/db", _env_file=None
    )
    assert settings.port == 8000


@pytest.mark.parametrize("port", ["0", "65536", "abc"])
def test_porta_invalida(monkeypatch, port):
    monkeypatch.setenv("PORT", port)
    with pytest.raises(ValidationError):
        Settings(
            database_url="postgresql+psycopg://user:secret@localhost/db", _env_file=None
        )
