import logging
import smtplib
import socket
from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from aegir_hotel.core.config import Settings, get_settings
from aegir_hotel.core.emails import EmailService

RECIPIENT = "ana@example.com"
BODY = "Corpo com um segredo-do-corpo."


def closed_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture
def sending_client():
    def build(smtp_port):
        settings = Settings(
            database_url="postgresql+psycopg://test:test@localhost:1/test",
            smtp_host="127.0.0.1",
            smtp_port=smtp_port,
            _env_file=None,
        )
        app = FastAPI()
        app.dependency_overrides[get_settings] = lambda: settings

        @app.post("/send", status_code=204)
        def send(emails: Annotated[EmailService, Depends()]) -> None:
            emails.send(to=RECIPIENT, subject="Assunto", body=BODY)

        return TestClient(app)

    return build


def assert_failure_logged_without_personal_data(caplog):
    records = [r for r in caplog.records if r.name == "aegir_hotel.core.emails"]
    assert [r.levelno for r in records] == [logging.ERROR]
    logged = caplog.text
    assert RECIPIENT not in logged and BODY not in logged


def test_unreachable_server_does_not_fail_the_response(sending_client, caplog):
    client = sending_client(closed_port())

    assert client.post("/send").status_code == 204

    assert_failure_logged_without_personal_data(caplog)


def test_refused_recipient_is_not_logged(sending_client, caplog, monkeypatch):
    # The exception of this failure carries the addresses it refused.
    class RefusingSMTP:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def send_message(self, message):
            raise smtplib.SMTPRecipientsRefused({RECIPIENT: (550, b"refused")})

    monkeypatch.setattr(smtplib, "SMTP", RefusingSMTP)

    assert sending_client(closed_port()).post("/send").status_code == 204

    assert_failure_logged_without_personal_data(caplog)


def test_smtp_settings_default_to_the_local_capture_service(monkeypatch):
    for name in ("SMTP_HOST", "SMTP_PORT", "EMAIL_REMETENTE"):
        monkeypatch.delenv(name, raising=False)

    settings = Settings(
        database_url="postgresql+psycopg://test:test@localhost:1/test",
        _env_file=None,
    )

    assert (settings.smtp_host, settings.smtp_port) == ("localhost", 1025)
    assert settings.email_remetente
