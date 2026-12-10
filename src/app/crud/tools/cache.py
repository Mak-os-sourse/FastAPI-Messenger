import json
import re
from collections.abc import Sequence
from typing import Any

from redis.asyncio import Redis

from app.core.settings import settings

_CACHE_VALUE_UNSAFE = re.compile(r"[^A-Za-z0-9_.-]")


def _escape_cache_value(value: Any) -> str:
    return _CACHE_VALUE_UNSAFE.sub(lambda match: f"%{ord(match.group()):02X}", str(value))


class CacheCrud:
    def __init__(self, prefix: str, keys: Sequence[str] | None = None):
        self.prefix = f"{settings.redis.namespace}:{prefix}"
        self.keys = keys

    async def add(self, redis: Redis, data: dict[Any, Any], ex: int | None = None) -> None:
        await redis.set(self._get_key(data), json.dumps(data, default=lambda o: None), ex=ex)

    async def get(self, redis: Redis, **kargs: Any) -> dict[Any, Any] | None:
        data = await self.get_all(redis, **kargs)
        if data:
            return data[0]
        return None

    async def get_all(
        self, redis: Redis, offset: int = 0, limit: int | None = 10, **kargs: Any
    ) -> list[dict[Any, Any]]:
        result: list[dict[Any, Any]] = []
        index = 0
        try:
            async for key in redis.scan_iter(match=self._get_match(kargs)):
                if index < offset:
                    index += 1
                    continue
                if limit is not None and len(result) >= limit:
                    break
                item = await redis.get(key)
                result.append(json.loads(str(item)))
        except json.JSONDecodeError:
            return []
        return result

    async def delete(self, redis: Redis, **kargs: Any) -> None:
        async for key in redis.scan_iter(match=self._get_match(kargs)):
            await redis.delete(key)

    async def pattern_delete(self, redis: Redis, **kargs: Any) -> None:
        async for key in redis.scan_iter(match=self._get_match(kargs, keys_match=True)):
            await redis.delete(key)

    def _get_data(self, data: dict[Any, Any]) -> str:
        if self.keys is None:
            return json.dumps(data, default=lambda o: None)
        result = {}
        for key in self.keys:
            result[key] = data[key]
        return json.dumps(data, default=lambda o: None)

    def _get_key(self, data: dict[Any, Any]) -> str:
        result = self.prefix + ":"
        items = self.keys if self.keys else data.keys()
        for key in items:
            result += f"{_escape_cache_value(data[key])}:{key}:"
        return result

    def _get_match(self, data: dict[Any, Any], keys_match: bool = False) -> str:
        match = f"{self.prefix}"
        for key, value in data.items():
            match += f"*:{_escape_cache_value(value)}:"
            if keys_match:
                match += f"*{key}*:*"
            else:
                match += f"{key}:*"
        return match
