import logging
import smtplib
from email.message import EmailMessage
from typing import ClassVar

from fastapi import BackgroundTasks

from aegir_hotel.core.config import AppSettings, Settings

logger = logging.getLogger(__name__)


class EmailService:
    """Send plain text e-mails after the response, without delivery guarantee."""

    _timeout_seconds: ClassVar[float] = 5.0

    def __init__(self, settings: AppSettings, tasks: BackgroundTasks) -> None:
        self._settings: Settings = settings
        self._tasks: BackgroundTasks = tasks

    def send(self, *, to: str, subject: str, body: str) -> None:
        self._tasks.add_task(self._deliver, to, subject, body)

    def _deliver(self, to: str, subject: str, body: str) -> None:
        try:
            message = EmailMessage()
            message["From"] = self._settings.email_remetente
            message["To"] = to
            message["Subject"] = subject
            message.set_content(body)

            with smtplib.SMTP(
                self._settings.smtp_host,
                self._settings.smtp_port,
                timeout=self._timeout_seconds,
            ) as smtp:
                _ = smtp.send_message(message)
        except Exception as exc:
            logger.error("E-mail delivery failed: %s", type(exc).__name__)
