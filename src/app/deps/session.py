from fastapi import Depends
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache
from app.core.db import db
from app.crud import ObjectSession


async def get_object_session(
    session: AsyncSession = Depends(db.get_session), cache: Redis = Depends(cache.get_redis)
) -> ObjectSession:
    return ObjectSession(db=session, redis=cache)
