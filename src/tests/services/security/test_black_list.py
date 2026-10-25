import pytest
from jwt import PyJWTError
from redis.asyncio import Redis

from app.core.settings import settings
from app.services.security import black_list, token


async def test_black_list(redis: Redis):
    refresh, access = token.create_tokens(1, "username", "user@example.com")

    await black_list.set(redis, access=access, refresh=refresh)

    assert await black_list.get(redis, access=access, refresh=refresh) == ("1", "1")
    access_ttl = await redis.ttl(f"{settings.redis.namespace}:token-blacklist:{access}:access")
    refresh_ttl = await redis.ttl(f"{settings.redis.namespace}:token-blacklist:{refresh}:refresh")
    assert 0 < access_ttl <= settings.jwt.access_exp
    assert 0 < refresh_ttl <= settings.jwt.refresh_exp


async def test_black_list_missing(redis: Redis):
    refresh, access = token.create_tokens(1, "username", "user@example.com")
    await black_list.set(redis, access=access)

    assert await black_list.get(redis, access=access, refresh=refresh) == ("1", None)


async def test_black_list_invalid_token(redis: Redis):
    with pytest.raises(PyJWTError):
        await black_list.set(redis, access="hello world!")

    assert await black_list.get(redis, access="hello world!") == (None, None)
