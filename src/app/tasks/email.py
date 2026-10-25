from app.tasks.broker import broker
from app.tasks.services.email import email_lib


@broker.task("send-email", retry_on_error=True, delay=15)
async def send_email(text: str, subject: str, to: str) -> None:
    await email_lib.send(text=text, Subject=subject, To=to, From="test")


@broker.task("send-verify-code", retry_on_error=True, delay=15)
async def send_verify_code(code: str, to: str) -> None:
    await send_email(text=code, subject="Verify code", to=to)
