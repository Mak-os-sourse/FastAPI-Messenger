from app.services.security import hash_lib


def test_hash():
    result = hash_lib.hash("password")

    assert result != "password"
    assert result == hash_lib.hash("password")


def test_verify():
    hashed = hash_lib.hash("password")

    assert hash_lib.verify("password", hashed)


def test_verify_wrong_password():
    hashed = hash_lib.hash("password")

    assert not hash_lib.verify("wrong-password", hashed)
