import asyncio

import pytest
from httpx_ws import WebSocketDisconnect

from app.schemas.notification import NotificationAction
from app.services.notification_messages import notification_messages
from app.services.security import token
from app.websocket.manager import ConnectionManager, RootManager
from tests.factories import UserFactory


class FakeWebSocket:
    def __init__(self) -> None:
        self.accepted = False
        self.messages: list[str] = []
        self.json_messages: list[dict] = []

    async def accept(self) -> None:
        self.accepted = True

    async def send_text(self, data: str) -> None:
        self.messages.append(data)

    async def send_json(self, data: dict) -> None:
        self.json_messages.append(data)


def _contains_disconnect(error: BaseException, code: int = 1008) -> bool:
    if isinstance(error, WebSocketDisconnect):
        return error.code == code
    if isinstance(error, BaseExceptionGroup):
        return any(_contains_disconnect(item, code) for item in error.exceptions)
    return False


async def test_ws_requires_valid_token(ws_client) -> None:
    user = await UserFactory.create()

    with pytest.raises(BaseExceptionGroup) as exc:
        async with ws_client(user.id, "invalid"):
            pass

    assert _contains_disconnect(exc.value)


async def test_ws_rejects_other_user(ws_client) -> None:
    user = await UserFactory.create()
    other = await UserFactory.create()
    _, access = token.create_tokens(id=user.id, username=user.username, email=user.email)

    with pytest.raises(BaseExceptionGroup) as exc:
        async with ws_client(other.id, access):
            pass

    assert _contains_disconnect(exc.value)


async def test_ws_accepts_valid_token(ws_client) -> None:
    user = await UserFactory.create()
    _, access = token.create_tokens(id=user.id, username=user.username, email=user.email)

    async with ws_client(user.id, access):
        pass


async def test_ws_receives_direct_notification(
    ws_client,
    client,
    redis,
    auth_user,
) -> None:
    user = await UserFactory.create()
    companion = await UserFactory.create()
    _, access = token.create_tokens(id=user.id, username=user.username, email=user.email)
    auth_user(user)

    created = await client.post(
        "/chat/direct/create",
        json={"companion_id": companion.id},
    )
    chat_id = created.json()["id"]

    async with ws_client(user.id, access) as ws:
        await asyncio.sleep(0.1)
        await notification_messages.send_message(
            redis,
            chat_id,
            NotificationAction.NEW_MESSAGE,
            {"content": "hello"},
        )
        data = await asyncio.wait_for(ws.receive_json(), timeout=1)
        await ws.close()

    assert data["action"] == NotificationAction.NEW_MESSAGE
    assert data["data"]["content"] == "hello"


async def test_manager_sends_to_all_user_connections() -> None:
    manager = ConnectionManager()
    first = FakeWebSocket()
    second = FakeWebSocket()
    other = FakeWebSocket()

    await manager.connect(1, first)  # type: ignore[arg-type]
    await manager.connect(1, second)  # type: ignore[arg-type]
    await manager.connect(2, other)  # type: ignore[arg-type]
    await manager.send_message(1, "hello")

    assert first.messages == ["hello"]
    assert second.messages == ["hello"]
    assert other.messages == []


async def test_room_manager_sends_json_to_room_members() -> None:
    manager = RootManager()
    first = FakeWebSocket()
    second = FakeWebSocket()
    other = FakeWebSocket()

    await manager.connect(10, 1, first)  # type: ignore[arg-type]
    await manager.connect(10, 2, second)  # type: ignore[arg-type]
    await manager.connect(11, 3, other)  # type: ignore[arg-type]
    await manager.send(10, 1, {"action": "Offer"})

    assert first.json_messages == []
    assert second.json_messages == [{"action": "Offer"}]
    assert other.json_messages == []

    manager.disconnect(10, 2, second)  # type: ignore[arg-type]
    await manager.send(10, None, {"action": "UserLeft"})

    assert first.json_messages == [{"action": "UserLeft"}]
    assert other.json_messages == []


async def test_manager_disconnects_user_connections() -> None:
    manager = ConnectionManager()
    first = FakeWebSocket()
    second = FakeWebSocket()

    await manager.connect(1, first)  # type: ignore[arg-type]
    await manager.connect(1, second)  # type: ignore[arg-type]

    manager.disconnect(1, first)  # type: ignore[arg-type]
    await manager.send_message(1, "after disconnect")

    assert first.messages == []
    assert second.messages == ["after disconnect"]

    manager.disconnect(1, second)  # type: ignore[arg-type]
    assert 1 not in manager.active_connections
