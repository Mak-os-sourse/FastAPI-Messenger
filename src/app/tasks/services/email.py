from email.mime.text import MIMEText
from unittest.mock import AsyncMock, Mock

from aiosmtplib import SMTP

from app.core.settings import settings


class EmailLib:
    def __init__(self, hostname: str, username: str, password: str, port: int = 587) -> None:
        self.smtp = SMTP(
            hostname=hostname, port=port, username=username, password=password, use_tls=True
        )

    async def send(self, text: str, From: str, To: str, Subject: str) -> None:
        messege = MIMEText(text)
        messege["To"] = To
        messege["From"] = From
        messege["Subject"] = Subject

        await self.smtp.send_message(messege)


if settings.test:
    SMTP = Mock()  # type: ignore[misc]
    smtp_mock = AsyncMock()
    SMTP.return_value = smtp_mock

email_lib = EmailLib(
    hostname=settings.email.hostname,
    username=settings.email.username,
    password=settings.email.password,
)
