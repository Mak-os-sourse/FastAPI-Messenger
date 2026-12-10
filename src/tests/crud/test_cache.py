from app.crud.tools.cache import CacheCrud


def test_cache_key_escapes_values() -> None:
    cache = CacheCrud("user", ["username"])

    key = cache._get_key({"username": "a*:b"})

    assert "a*:b" not in key
    assert "a%2A%3Ab" in key


def test_cache_match_escapes_values() -> None:
    cache = CacheCrud("user", ["username"])

    match = cache._get_match({"username": "a*:b"})

    assert "a*:b" not in match
    assert "a%2A%3Ab" in match
