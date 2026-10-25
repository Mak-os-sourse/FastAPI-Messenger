import time

import pytest
from jwt import ExpiredSignatureError, PyJWTError

from app.services.security import token


def test_create_tokens():
    refresh, access = token.create_tokens(1, "username", "user@example.com")

    refresh_data = token.decode(refresh)
    access_data = token.decode(access)
    assert refresh_data["id"] == access_data["id"] == 1
    assert refresh_data["username"] == access_data["username"] == "username"
    assert refresh_data["email"] == access_data["email"] == "user@example.com"
    assert refresh_data["exp"]
    assert access_data["exp"]


def test_decode_expired_token():
    encoded = token.encode(1, "username", "user@example.com", exp=int(time.time()) - 1)

    with pytest.raises(ExpiredSignatureError):
        token.decode(encoded)

    assert token.decode(encoded, verify_exp=False)["id"] == 1


def test_decode_invalid_token():
    with pytest.raises(PyJWTError):
        token.decode("invalid-token")
