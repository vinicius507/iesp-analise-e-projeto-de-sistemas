from typing import NamedTuple

import pytest

from aegir_hotel.core.emails import EmailService


class Email(NamedTuple):
    to: str
    subject: str
    body: str


@pytest.fixture(autouse=True)
def emails(client):
    """Capture the e-mails; autouse, so no test of the module reaches SMTP."""

    captured = []

    class CapturingEmailService:
        def send(self, *, to, subject, body):
            captured.append(Email(to, subject, body))

    client.app.dependency_overrides[EmailService] = CapturingEmailService
    return captured
