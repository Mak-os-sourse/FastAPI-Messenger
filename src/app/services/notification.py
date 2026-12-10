import asyncio
import json
from abc import ABC, abstractmethod
from collections.abc import AsyncIterable
from typing import Any, cast

from redis.asyncio import Redis
from redis.asyncio.client import PubSub


class Notification(ABC):
    @abstractmethod
    async def send_message(self, redis: Redis, key: str, data: dict[Any, Any]) -> None:
        await redis.publish(key, json.dumps(data))

    @abstractmethod
    async def listen(
        self,
        redis: Redis,
        sleep: float = 0.2,
        *args: str,
    ) -> AsyncIterable[dict[Any, Any] | None]:
        pubsub = redis.pubsub()
        await pubsub.subscribe(*args)
        try:
            while True:
                data = await self._get_message(pubsub)
                yield data
                await asyncio.sleep(sleep)
        finally:
            await pubsub.unsubscribe(*args)
            await pubsub.aclose()

    async def _get_message(self, pubsub: PubSub) -> dict[Any, Any] | None:
        message = await pubsub.get_message(ignore_subscribe_messages=True)
        if message is None:
            return None
        data = json.loads(message["data"])
        return cast(dict[Any, Any], data)
