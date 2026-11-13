from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncEngine

from aegir_hotel.app import create_app
from aegir_hotel.core.config import Settings


def test_startup_with_invalid_environment_fails_before_requests(monkeypatch):
    # The environment wins over `.env`, and the driver validation rejects this URL.
    monkeypatch.setenv("DATABASE_URL", "postgresql://user@localhost/db")
    with pytest.raises(ValidationError), TestClient(create_app()) as client:
        client.get("/api/health")


def test_lifespan_disposes_overridden_engine_without_reading_environment(
    monkeypatch, tmp_path, make_app
):
    # Without DATABASE_URL nor `.env`, reading the real settings would fail.
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.chdir(tmp_path)
    settings = Settings(
        database_url="postgresql+psycopg://test:test@localhost:1/test",
        _env_file=None,
    )
    engine = AsyncMock(spec=AsyncEngine)
    with TestClient(make_app(settings, engine)):
        engine.dispose.assert_not_awaited()
    engine.dispose.assert_awaited_once()
