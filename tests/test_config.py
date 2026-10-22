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


def test_dotenv_optional(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:secret@localhost/db")
    assert Settings(_env_file=tmp_path / "missing").database_url.path == "/db"
