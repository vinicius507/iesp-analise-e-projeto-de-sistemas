import asyncio
import logging
import time
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncEngine

import aegir_hotel.app as app_module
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
        expiration_interval_seconds=0,
        _env_file=None,
    )
    engine = AsyncMock(spec=AsyncEngine)
    with TestClient(make_app(settings, engine)):
        engine.dispose.assert_not_awaited()
    engine.dispose.assert_awaited_once()


def test_lifespan_starts_and_stops_expiration_task_with_default_interval(
    monkeypatch, make_app
):
    monkeypatch.delenv("EXPIRATION_INTERVAL_SECONDS", raising=False)
    settings = Settings(
        database_url="postgresql+psycopg://test:test@localhost:1/test",
        _env_file=None,
    )
    assert settings.expiration_interval_seconds == 300.0

    created_tasks: list[asyncio.Task[None]] = []
    real_create_task = asyncio.create_task

    def spy_create_task(coro, *args, **kwargs):
        task = real_create_task(coro, *args, **kwargs)
        created_tasks.append(task)
        return task

    monkeypatch.setattr(asyncio, "create_task", spy_create_task)
    engine = AsyncMock(spec=AsyncEngine)

    with TestClient(make_app(settings, engine)):
        assert len(created_tasks) == 1
        assert not created_tasks[0].done()

    assert created_tasks[0].done()
    assert created_tasks[0].cancelled()
    engine.dispose.assert_awaited_once()


def test_lifespan_does_not_start_expiration_task_when_interval_is_zero(
    monkeypatch, make_app
):
    settings = Settings(
        database_url="postgresql+psycopg://test:test@localhost:1/test",
        expiration_interval_seconds=0,
        _env_file=None,
    )
    created_tasks: list[asyncio.Task[None]] = []
    real_create_task = asyncio.create_task

    def spy_create_task(coro, *args, **kwargs):
        task = real_create_task(coro, *args, **kwargs)
        created_tasks.append(task)
        return task

    monkeypatch.setattr(asyncio, "create_task", spy_create_task)
    engine = AsyncMock(spec=AsyncEngine)

    with TestClient(make_app(settings, engine)):
        assert created_tasks == []

    engine.dispose.assert_awaited_once()


def test_expiration_loop_logs_only_exception_type_and_keeps_running(
    caplog, monkeypatch, make_app
):
    calls = 0

    async def failing_expiration(session, settings):
        nonlocal calls
        calls += 1
        raise RuntimeError("segredo")

    monkeypatch.setattr(app_module, "executar_expiracao", failing_expiration)
    settings = Settings(
        database_url="postgresql+psycopg://test:test@localhost:1/test",
        expiration_interval_seconds=0.01,
        _env_file=None,
    )
    engine = AsyncMock(spec=AsyncEngine)

    with caplog.at_level(logging.ERROR, logger="aegir_hotel.app"):
        with TestClient(make_app(settings, engine)):
            deadline = time.monotonic() + 2.0
            while calls < 2 and time.monotonic() < deadline:
                time.sleep(0.01)

    assert calls >= 2
    records = [r for r in caplog.records if r.name == "aegir_hotel.app"]
    assert records
    assert all(r.levelno == logging.ERROR for r in records)
    assert "RuntimeError" in caplog.text
    assert "segredo" not in caplog.text
    engine.dispose.assert_awaited_once()
