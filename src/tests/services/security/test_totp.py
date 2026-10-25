from io import BytesIO

import pyotp
from PIL import Image

from app.services.security import totp


def test_gen_uri():
    secret = totp.gen_secret_key()

    uri = totp.gen_uri(secret, "username")

    parsed = pyotp.parse_uri(uri)
    assert parsed.secret == secret
    assert parsed.name == "username"
    assert parsed.issuer == "Messager"


def test_gen_qrcode():
    secret = totp.gen_secret_key()

    result = totp.gen_qrcode(secret, "username")

    with Image.open(BytesIO(result)) as image:
        assert image.format == "JPEG"


def test_verify():
    secret = totp.gen_secret_key()
    code = pyotp.TOTP(secret).now()

    assert totp.verify(code, secret)
