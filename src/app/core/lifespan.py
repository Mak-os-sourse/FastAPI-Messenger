from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.aws.s3 import s3
from app.core.cache import cache
from app.core.db import db
from app.core.settings import settings
from app.models import *


@asynccontextmanager
async def lifespan() -> AsyncGenerator[None]:
    db.init(settings.db.url)
    cache.init(settings.redis.url)

    await s3.init(
        url=settings.s3.url,
        user=settings.s3.user,
        password=settings.s3.password,
    )
    await db.metadata_create_all()

    yield

    await cache.close()
    await s3.close()


@asynccontextmanager
async def lifespan_app(app: FastAPI) -> AsyncGenerator[None]:
    async with lifespan():
        yield
