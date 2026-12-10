import asyncio
import json

from redis.asyncio import Redis

from app.schemas.notification import NotificationMessage, WebSocketNotificationResponse
from app.services.notification_messages import (
    NotificationChatRegistry,
    notification_messages,
)


def test_chat_registry_adds_and_returns_ids() -> None:
    registry = NotificationChatRegistry()
    registry.add(user_id=1, chat_id=2)
    registry.add(user_id=1, chat_id=3)
    registry.add(user_id=2, chat_id=4)

    assert registry.get_chat_ids(1) == [2, 3]
    assert registry.get_chat_ids(2) == [4]
    assert registry.get_chat_ids(3) == []


async def test_send_message_publishes_action_and_data(redis: Redis) -> None:
    pubsub = redis.pubsub()
    channel = notification_messages._channel(1)
    await pubsub.subscribe(channel)

    await notification_messages.send_message(
        redis,
        chat_id=1,
        action="NewMessage",
        data={"content": "hello"},
    )
    await pubsub.get_message(ignore_subscribe_messages=True, timeout=1)
    message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1)
    await pubsub.aclose()

    assert message is not None
    assert json.loads(message["data"]) == {
        "action": "NewMessage",
        "data": {"content": "hello"},
    }


async def test_listen_returns_notification_message(redis: Redis) -> None:
    async def publish() -> None:
        await asyncio.sleep(0.05)
        await notification_messages.send_message(
            redis,
            chat_id=1,
            action="NewMessage",
            data={"content": "hello"},
        )

    async def first_message() -> NotificationMessage:
        async for message in notification_messages.listen(
            redis,
            chat_ids=[1],
            get_chat_ids=lambda: [1],
            sleep=0,
        ):
            if message is not None:
                return message
        raise AssertionError("notification_messages was not received")

    publisher = asyncio.create_task(publish())
    try:
        message = await asyncio.wait_for(first_message(), timeout=1)
    finally:
        await publisher

    assert isinstance(message, NotificationMessage)
    assert message.action == "NewMessage"
    assert message.data == {"content": "hello"}


def test_websocket_notification_response_from_message() -> None:
    message = NotificationMessage(action="NewMessage", data={"content": "hello"})

    response = WebSocketNotificationResponse(
        action=message.action,
        data=message.data,
    )

    assert response.model_dump() == {
        "action": "NewMessage",
        "message": None,
        "data": {"content": "hello"},
    }
