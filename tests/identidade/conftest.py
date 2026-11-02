from datetime import UTC, datetime
from uuid import uuid4

import jwt
import pytest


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
