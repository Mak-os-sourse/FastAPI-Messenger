from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import pytest_asyncio
from anyio import EndOfStream
from httpx import ASGITransport, AsyncClient
from httpx_ws import AsyncWebSocketSession, aconnect_ws
from httpx_ws.transport import ASGIWebSocketTransport
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.aws import S3Storage, get_storage, s3
from app.core.cache import cache
from app.core.db import db
from app.core.settings import settings
from app.crud import ObjectSession
from app.deps.auth import auth_user as auth_user_deps
from app.main import app
from app.models import *
from tests.factories.base import _session_manager


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup():
    db.init(settings.db.url)
    cache.init(settings.redis.url)
    await s3.init(settings.s3.url, user=settings.s3.user, password=settings.s3.password)
    await db.metadata_create_all()
    yield
    await db.metadata_drop_all()
    await cache.close()
    await s3.close()


@pytest_asyncio.fixture()
async def redis():
    async with Redis(connection_pool=cache.pool) as redis:
        yield redis
        await redis.flushall()


@pytest_asyncio.fixture()
async def session():
    async with db.sessionmaker() as session:
        _session_manager.session = session
        yield session
        await session.rollback()


@pytest_asyncio.fixture()
async def object_session(session: AsyncSession, redis: Redis):
    return ObjectSession(session, redis)


@pytest_asyncio.fixture()
async def storage():
    yield S3Storage(s3.client)


@pytest_asyncio.fixture()
async def client(session, redis, storage):
    app.dependency_overrides[db.get_session] = lambda: session
    app.dependency_overrides[cache.get_redis] = lambda: redis
    app.dependency_overrides[get_storage] = lambda: storage
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


def is_ws_end_of_stream(error: BaseException) -> bool:
    if isinstance(error, EndOfStream):
        return True
    if isinstance(error, BaseExceptionGroup):
        return all(is_ws_end_of_stream(item) for item in error.exceptions)
    return False


@pytest_asyncio.fixture()
async def ws_client(session, redis, storage):
    app.dependency_overrides[db.get_session] = lambda: session
    app.dependency_overrides[cache.get_redis] = lambda: redis
    app.dependency_overrides[get_storage] = lambda: storage

    @asynccontextmanager
    async def ws(
        user_id: int,
        token_value: str,
        path: str | None = None,
    ) -> AsyncGenerator[AsyncWebSocketSession]:
        url = path or f"/ws/{user_id}"
        try:
            async with (
                AsyncClient(
                    transport=ASGIWebSocketTransport(app=app),
                    base_url="http://test",
                ) as client,
                aconnect_ws(f"{url}?token={token_value}", client) as ws_session,
            ):
                yield ws_session
        except BaseExceptionGroup as error:
            if not is_ws_end_of_stream(error):
                raise

    yield ws
    app.dependency_overrides.clear()


@pytest_asyncio.fixture()
async def auth_user():
    def func(user: User):
        app.dependency_overrides[auth_user_deps] = lambda: user

    yield func
