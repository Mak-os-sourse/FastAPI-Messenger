from app.tasks.email import send_email, send_verify_code
from app.tasks.services.email import smtp_mock
from tests.fake import fake


async def test_send_email():
    to = fake.name()
    subject = fake.name()
    text = fake.text()
    await send_email(text=text, subject=subject, to=to)

    messege = smtp_mock.send_message.call_args[0][0]
    assert messege.get_payload(decode=True).decode() == text
    assert messege["To"] == to
    assert messege["Subject"] == subject
    smtp_mock.send_message.assert_any_await(messege)


async def test_send_verify_code():
    to = fake.name()
    code = "5290"
    await send_verify_code(code=code, to=to)

    messege = smtp_mock.send_message.call_args[0][0]
    assert code in messege.get_payload(decode=True).decode()
    assert messege["To"] == to
    smtp_mock.send_message.assert_any_await(messege)
