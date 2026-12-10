from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base import Base
from app.crud.tools.cache import CacheCrud
from app.crud.tools.db import BaseCRUD


@dataclass(slots=True)
class ObjectSession:
    db: AsyncSession
    redis: Redis


class ObjectCrud[T: Base]:
    def __init__(self, model: type[T], cache_crud: CacheCrud | None = None):
        self.model = model
        self.db_crud: BaseCRUD[T] = BaseCRUD(model)
        self.cache_crud = cache_crud

    async def add(self, session: ObjectSession, **kargs: Any) -> T:
        result = await self.db_crud.add(session.db, **kargs)
        data = result.model_dump()
        if self.cache_crud:
            await self.cache_crud.add(session.redis, data)
        return result

    async def add_on_conflict_do_nothing(
        self,
        session: ObjectSession,
        constraint: str,
        **kargs: Any,
    ) -> T | None:
        result = await self.db_crud.add_on_conflict_do_nothing(
            session.db,
            constraint,
            **kargs,
        )
        if result is not None and self.cache_crud:
            await self.cache_crud.add(session.redis, result.model_dump())
        return result

    async def get_one(self, session: ObjectSession, **fields: Any) -> T | None:
        data = await self.get_all(session, fields)
        if data:
            return data[0]
        return None

    async def get_all(
        self,
        session: ObjectSession,
        fields: dict[str, Any],
        offset: int = 0,
        limit: int | None = 10,
    ) -> Sequence[T]:
        data = None
        if self.cache_crud:
            data = await self.cache_crud.get_all(
                session.redis, offset=offset, limit=limit, **fields
            )

        if not data:
            result = await self.db_crud.get_all(session.db, fields, offset=offset, limit=limit)
            for model in result:
                if self.cache_crud:
                    await self.cache_crud.add(session.redis, model.model_dump())
            return result

        result = []
        for item in data:
            result.append(self.model(**item))
        return result

    async def delete(self, session: ObjectSession, id: int, **kargs: Any) -> None:
        await self.db_crud.delete(session.db, id=id, **kargs)
        if self.cache_crud:
            await self.cache_crud.pattern_delete(session.redis, id=id, **kargs)

    async def update(self, session: ObjectSession, id: int, **kargs: Any) -> T:
        result = await self.db_crud.update(session.db, id=id, **kargs)
        if self.cache_crud:
            await self.cache_crud.delete(session.redis, id=id)
            await self.cache_crud.add(session.redis, result.model_dump())
        return result
