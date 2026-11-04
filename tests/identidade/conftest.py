import re
from datetime import UTC, datetime
from typing import NamedTuple
from uuid import uuid4

import jwt
import pytest
from sqlalchemy import create_engine, text

from aegir_hotel.core.emails import EmailService


class Email(NamedTuple):
    to: str
    subject: str
    body: str

    @property
    def token(self):
        return re.search(r"/redefinir-senha#token=(\S+)", self.body).group(1)


@pytest.fixture
def emails(client):
    """Capture what the app sends; the real service is tested against a closed port."""
    captured = []

    class CapturingEmailService:
        def send(self, *, to, subject, body):
            captured.append(Email(to, subject, body))

    client.app.dependency_overrides[EmailService] = CapturingEmailService
    return captured


@pytest.fixture
def execute_sql(migrated_database):
    """Adjust deadlines and instants, which the API does not expose, without mocks."""
    engine = create_engine(migrated_database)

    def execute(statement, **params):
        with engine.begin() as connection:
            result = connection.execute(text(statement), params)
            return result.all() if result.returns_rows else None

    try:
        yield execute
    finally:
        engine.dispose()


@pytest.fixture
def cadastro():
    return {
        "nome": "  Ána  D'Ávila-Sá  ",
        "email": f"Ana-{uuid4()}@example.com",
        "senha": " Á🙂  b1  ",
    }


@pytest.fixture
def clock(monkeypatch):
    from aegir_hotel.modules.identidade import tokens

    class Clock(datetime):
        instant = datetime.now(UTC).replace(microsecond=0)

        @classmethod
        def now(cls, tz=None):
            return cls.fromtimestamp(cls.instant.timestamp(), tz)

    monkeypatch.setattr(tokens, "datetime", Clock)
    monkeypatch.setattr(jwt.api_jwt, "datetime", Clock)
    return Clock
