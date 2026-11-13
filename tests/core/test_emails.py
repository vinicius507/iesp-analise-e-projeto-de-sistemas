import logging
import smtplib
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from aegir_hotel.core.config import Settings, get_settings
from aegir_hotel.core.emails import EmailService

RECIPIENT = "ana@example.com"


def test_refused_recipient_is_not_logged(caplog, monkeypatch):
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
    settings = Settings(
        database_url="postgresql+psycopg://test:test@localhost:1/test",
        _env_file=None,
    )
    app = FastAPI()
    app.dependency_overrides[get_settings] = lambda: settings

    @app.post("/send", status_code=204)
    def send(emails: Annotated[EmailService, Depends()]) -> None:
        emails.send(to=RECIPIENT, subject="Assunto", body="Corpo")

    assert TestClient(app).post("/send").status_code == 204

    records = [r for r in caplog.records if r.name == "aegir_hotel.core.emails"]
    assert [r.levelno for r in records] == [logging.ERROR]
    assert RECIPIENT not in caplog.text
