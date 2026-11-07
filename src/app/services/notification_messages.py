from typing import Any

from redis.asyncio import Redis

from app.services.notification import Notification


class NotificationMessages(Notification):
    async def send_message(self, redis: Redis, chat_id: int, data: dict[Any, Any]) -> None:
        await super().send_message(redis, f"notification:{chat_id}:chat_id", data)

    async def listen(self, redis: Redis, chats_id: list[int], sleep: float | int = 0.2):
        return super().listen(redis, sleep * [f"notification:{id}:chat_id" for id in chats_id])


notification_messages = NotificationMessages()
