import asyncio
from collections.abc import AsyncIterable, Callable
from typing import Any

from redis.asyncio import Redis

from app.core.settings import settings
from app.schemas.notification import NotificationMessage
from app.services.notification import Notification


class NotificationChatRegistry:
    def __init__(self) -> None:
        self._chats: dict[int, set[int]] = {}

    def add(self, user_id: int, chat_id: int) -> None:
        self._chats.setdefault(user_id, set()).add(chat_id)

    def get_chat_ids(self, user_id: int) -> list[int]:
        if user_id in self._chats:
            return list(self._chats.pop(user_id))
        return []


class NotificationMessages(Notification):
    def _channel(self, chat_id: int) -> str:
        return f"{settings.redis.namespace}:notification:{chat_id}:chat_id"

    def _channels(self, chats_id: list[int]) -> list[str]:
        return [self._channel(chat_id) for chat_id in chats_id]

    async def send_message(
        self,
        redis: Redis,
        chat_id: int,
        action: str,
        data: dict[str, Any],
    ) -> None:
        message = NotificationMessage(action=action, data=data)
        await super().send_message(redis, self._channel(chat_id), message.model_dump())

    async def listen(
        self,
        redis: Redis,
        chat_ids: list[int],
        get_chat_ids: Callable[[], list[int]],
        sleep: float = 0.2,
    ) -> AsyncIterable[NotificationMessage | None]:
        pubsub = redis.pubsub()
        await pubsub.subscribe(*self._channels(chat_ids))

        try:
            while True:
                channels = get_chat_ids()
                if channels:
                    await pubsub.subscribe(*self._channels(channels))

                data = await self._get_message(pubsub)
                if data is None:
                    yield None
                else:
                    yield NotificationMessage(**data)
                await asyncio.sleep(sleep)
        finally:
            await pubsub.unsubscribe(*self._channels(channels))
            await pubsub.aclose()


notification_messages = NotificationMessages()
notification_chat_registry = NotificationChatRegistry()
