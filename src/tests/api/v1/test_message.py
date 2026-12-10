from typing import Any

import pytest
from botocore.exceptions import ClientError
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.aws import S3Storage
from app.core.settings import settings
from app.models import Chat, Message, Reaction, User
from app.schemas.notification import NotificationAction
from tests.factories import (
    ChatDirectFactory,
    ChatFactory,
    ChatRelationshipsFactory,
    MediaRelationFactory,
    MessageFactory,
    ReactionFactory,
    RoleFactory,
    UserFactory,
)


async def add_group_member(
    chat: Chat,
    *,
    is_owner: bool = False,
    is_banned: bool = False,
    **role_permissions: bool,
) -> User:
    role = await RoleFactory.create(chat_id=chat.id, **role_permissions)
    user = await UserFactory.create()
    await ChatRelationshipsFactory.create(
        chat_id=chat.id,
        user=user,
        role_id=role.id,
        is_owner=is_owner,
        is_banned=is_banned,
    )
    return user


async def create_group_member(
    *,
    is_owner: bool = False,
    is_banned: bool = False,
    **role_permissions: bool,
) -> tuple[Chat, User]:
    chat = await ChatFactory.create(type="group")
    user = await add_group_member(
        chat,
        is_owner=is_owner,
        is_banned=is_banned,
        **role_permissions,
    )
    return chat, user


async def create_direct_chat() -> tuple[Chat, User, User]:
    user = await UserFactory.create()
    companion = await UserFactory.create()
    chat = await ChatFactory.create()
    await ChatDirectFactory.create(
        id=chat.id,
        user_id_one=user.id,
        user_id_two=companion.id,
    )
    return chat, user, companion


@pytest.fixture
def notifications(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    from app.services.notification_messages import notification_messages

    calls: list[dict[str, Any]] = []

    async def fake_send_message(redis, chat_id, action, data) -> None:
        calls.append({"chat_id": chat_id, "action": action, "data": data})

    monkeypatch.setattr(notification_messages, "send_message", fake_send_message)
    return calls


async def test_send_message_group_allowed(
    session: AsyncSession,
    client: AsyncClient,
    auth_user,
) -> None:
    chat, user = await create_group_member(can_send_message=True)
    auth_user(user)

    res = await client.post(
        f"/chat/{chat.id}/messages/send",
        json={"content": "hello"},
    )
    data = res.json()

    assert res.status_code == 200
    assert data["chat_id"] == chat.id
    assert data["content"] == "hello"
    assert await session.get(Message, data["id"]) is not None


async def test_send_message_requires_permission(
    client: AsyncClient,
    auth_user,
) -> None:
    chat, user = await create_group_member()
    auth_user(user)

    res = await client.post(
        f"/chat/{chat.id}/messages/send",
        json={"content": "hello"},
    )

    assert res.status_code == 403


async def test_send_message_direct(client: AsyncClient, auth_user) -> None:
    chat, user, _ = await create_direct_chat()
    auth_user(user)

    res = await client.post(
        f"/chat/{chat.id}/messages/send",
        json={"content": "direct"},
    )

    assert res.status_code == 200
    assert res.json()["chat_id"] == chat.id


async def test_send_media_group(
    session: AsyncSession,
    client: AsyncClient,
    storage: S3Storage,
    auth_user,
    notifications,
) -> None:
    chat, user = await create_group_member(can_send_media=True)
    auth_user(user)

    res = await client.post(
        f"/chat/{chat.id}/messages/send-media",
        data={"content": "caption"},
        files=[
            ("files", ("first.jpg", b"first", "image/jpeg")),
        ],
    )
    data = res.json()
    message_id = data["id"]
    base_url = f"{settings.s3.url.rstrip('/')}/{settings.s3.message_media}"
    expected_urls = [f"{base_url}/message-{message_id}-1.jpg"]

    assert res.status_code == 200
    assert data["chat_id"] == chat.id
    assert data["user_id"] == user.id
    assert data["content"] == "caption"
    assert [item["url"] for item in data["media_relation"]] == expected_urls
    assert await session.get(Message, message_id) is not None
    assert (
        await storage.get(
            bucket=settings.s3.message_media,
            key=f"message-{message_id}-1.jpg",
        )
        == b"first"
    )
    assert notifications[0]["action"] == NotificationAction.NEW_MESSAGE
    assert notifications[0]["chat_id"] == chat.id


async def test_send_media_rejects_too_many_files(
    client: AsyncClient,
    auth_user,
) -> None:
    chat, user = await create_group_member(can_send_media=True)
    auth_user(user)

    res = await client.post(
        f"/chat/{chat.id}/messages/send-media",
        data={"content": "caption"},
        files=[
            ("files", (f"photo-{index}.jpg", b"media", "image/jpeg"))
            for index in range(settings.message.max_files + 1)
        ],
    )

    assert res.status_code == 400


async def test_send_media_requires_permission(client: AsyncClient, auth_user) -> None:
    chat, user = await create_group_member(can_send_message=True)
    auth_user(user)

    res = await client.post(
        f"/chat/{chat.id}/messages/send-media",
        data={"content": "caption"},
        files=[("files", ("photo.jpg", b"media", "image/jpeg"))],
    )

    assert res.status_code == 403


async def test_update_own_message(
    session: AsyncSession,
    client: AsyncClient,
    auth_user,
) -> None:
    chat, user = await create_group_member(
        can_send_message=True,
        can_manage_message=True,
    )
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="old",
    )
    auth_user(user)

    res = await client.patch(
        f"/chat/{chat.id}/messages/{message.id}/update",
        json={"content": "new"},
    )
    updated = await session.get(Message, message.id)

    assert res.status_code == 200
    assert res.json()["content"] == "new"
    assert updated is not None
    assert updated.content == "new"


async def test_update_other_message_requires_manage(
    client: AsyncClient,
    auth_user,
) -> None:
    chat, owner = await create_group_member(can_send_message=True, is_owner=True)
    member = await add_group_member(chat)
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=owner.id,
        content="owner message",
    )
    auth_user(member)

    res = await client.patch(
        f"/chat/{chat.id}/messages/{message.id}/update",
        json={"content": "edited"},
    )

    assert res.status_code == 403


async def test_update_other_message_with_manage(
    client: AsyncClient,
    auth_user,
) -> None:
    chat, owner = await create_group_member(can_send_message=True, is_owner=True)
    manager = await add_group_member(chat, can_manage_message=True)
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=owner.id,
        content="owner message",
    )
    auth_user(manager)

    res = await client.patch(
        f"/chat/{chat.id}/messages/{message.id}/update",
        json={"content": "managed"},
    )

    assert res.status_code == 200
    assert res.json()["content"] == "managed"


async def test_update_message_with_reaction_and_media(
    client: AsyncClient,
    auth_user,
) -> None:
    chat, user = await create_group_member(
        can_send_message=True,
        can_manage_message=True,
    )
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="old",
    )
    await ReactionFactory.create(message_id=message.id, user_id=user.id)
    await MediaRelationFactory.create(
        message_id=message.id,
        url="http://example.com/media.jpg",
    )
    auth_user(user)

    res = await client.patch(
        f"/chat/{chat.id}/messages/{message.id}/update",
        json={"content": "new"},
    )
    data = res.json()

    assert res.status_code == 200
    assert data["reactions"][0]["reaction"] == "👍"
    assert data["media_relation"][0]["url"] == "http://example.com/media.jpg"


async def test_delete_own_message(
    session: AsyncSession,
    client: AsyncClient,
    auth_user,
) -> None:
    chat, user = await create_group_member(
        can_send_message=True,
        can_manage_message=True,
    )
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="delete me",
    )
    message_id = message.id
    auth_user(user)

    res = await client.delete(f"/chat/{chat.id}/messages/{message_id}/delete")
    session.expunge_all()

    assert res.status_code == 200
    assert await session.get(Message, message_id) is None


async def test_add_reaction(
    session: AsyncSession,
    client: AsyncClient,
    auth_user,
) -> None:
    chat, user = await create_group_member(
        can_send_message=True,
        can_send_react=True,
    )
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="react",
    )
    auth_user(user)

    res = await client.post(
        f"/chat/{chat.id}/messages/{message.id}/reactions/add",
        json={"reaction": "👍"},
    )
    data = res.json()

    assert res.status_code == 200
    assert data["message_id"] == message.id
    assert data["user_id"] == user.id
    assert data["reaction"] == "👍"
    assert await session.get(Reaction, data["id"]) is not None


async def test_add_reaction_requires_permission(
    client: AsyncClient,
    auth_user,
) -> None:
    chat, user = await create_group_member(can_send_message=True)
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="react",
    )
    auth_user(user)

    res = await client.post(
        f"/chat/{chat.id}/messages/{message.id}/reactions/add",
        json={"reaction": "👍"},
    )

    assert res.status_code == 403


async def test_add_reaction_accepts_composed_emoji(
    client: AsyncClient,
    auth_user,
) -> None:
    chat, user = await create_group_member(
        can_send_message=True,
        can_send_react=True,
    )
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="react",
    )
    auth_user(user)

    res = await client.post(
        f"/chat/{chat.id}/messages/{message.id}/reactions/add",
        json={"reaction": "👨‍👩‍👧‍👦"},
    )

    assert res.status_code == 200
    assert res.json()["reaction"] == "👨‍👩‍👧‍👦"


@pytest.mark.parametrize("reaction", ["a", "1", " ", "😀😀"])
async def test_add_reaction_rejects_non_emoji(
    client: AsyncClient,
    auth_user,
    reaction: str,
) -> None:
    chat, user = await create_group_member(
        can_send_message=True,
        can_send_react=True,
    )
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="react",
    )
    auth_user(user)

    res = await client.post(
        f"/chat/{chat.id}/messages/{message.id}/reactions/add",
        json={"reaction": reaction},
    )

    assert res.status_code == 422


async def test_add_reaction_duplicate(client: AsyncClient, auth_user) -> None:
    chat, user = await create_group_member(
        can_send_message=True,
        can_send_react=True,
    )
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="react",
    )
    auth_user(user)
    url = f"/chat/{chat.id}/messages/{message.id}/reactions/add"

    first = await client.post(url, json={"reaction": "👍"})
    second = await client.post(url, json={"reaction": "👍"})

    assert first.status_code == 200
    assert second.status_code == 409


async def test_delete_own_reaction(client: AsyncClient, auth_user) -> None:
    chat, user = await create_group_member(
        can_send_message=True,
        can_send_react=True,
        can_manage_message=True,
    )
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="react",
    )
    reaction = await ReactionFactory.create(
        message_id=message.id,
        user_id=user.id,
    )
    auth_user(user)

    res = await client.delete(
        f"/chat/{chat.id}/messages/{message.id}/reactions/{reaction.id}/delete"
    )

    assert res.status_code == 200
    assert res.json()["success"] is True


async def test_direct_update_only_own_message(client: AsyncClient, auth_user) -> None:
    chat, user, companion = await create_direct_chat()
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="direct",
    )

    auth_user(companion)
    res = await client.patch(
        f"/chat/{chat.id}/messages/{message.id}/update",
        json={"content": "foreign update"},
    )

    assert res.status_code == 403


async def test_direct_delete_only_own_message(client: AsyncClient, auth_user) -> None:
    chat, user, companion = await create_direct_chat()
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="direct",
    )

    auth_user(companion)
    res = await client.delete(f"/chat/{chat.id}/messages/{message.id}/delete")

    assert res.status_code == 403


async def test_direct_delete_only_own_reaction(client: AsyncClient, auth_user) -> None:
    chat, user, companion = await create_direct_chat()
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="direct",
    )
    reaction = await ReactionFactory.create(
        message_id=message.id,
        user_id=user.id,
    )

    auth_user(companion)
    res = await client.delete(
        f"/chat/{chat.id}/messages/{message.id}/reactions/{reaction.id}/delete"
    )

    assert res.status_code == 403


async def test_send_message_publishes_notification(
    client: AsyncClient,
    auth_user,
    notifications,
) -> None:
    chat, user = await create_group_member(can_send_message=True)
    auth_user(user)

    res = await client.post(
        f"/chat/{chat.id}/messages/send",
        json={"content": "hello"},
    )
    data = res.json()

    assert notifications[0]["action"] == NotificationAction.NEW_MESSAGE
    assert notifications[0]["chat_id"] == chat.id
    assert notifications[0]["data"]["id"] == data["id"]
    assert notifications[0]["data"]["content"] == "hello"


async def test_update_message_publishes_notification(
    client: AsyncClient,
    auth_user,
    notifications,
) -> None:
    chat, user = await create_group_member(
        can_send_message=True,
        can_manage_message=True,
    )
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="old",
    )
    auth_user(user)

    await client.patch(
        f"/chat/{chat.id}/messages/{message.id}/update",
        json={"content": "new"},
    )

    assert notifications[0]["action"] == NotificationAction.UPDATE_MESSAGE
    assert notifications[0]["chat_id"] == chat.id
    assert notifications[0]["data"]["content"] == "new"


async def test_delete_message_publishes_notification(
    client: AsyncClient,
    auth_user,
    notifications,
) -> None:
    chat, user = await create_group_member(
        can_send_message=True,
        can_manage_message=True,
    )
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="delete me",
    )
    auth_user(user)

    await client.delete(f"/chat/{chat.id}/messages/{message.id}/delete")

    assert notifications[0]["action"] == NotificationAction.DELETE_MESSAGE
    assert notifications[0]["chat_id"] == chat.id
    assert notifications[0]["data"] == {"id": message.id, "chat_id": chat.id}


async def test_add_reaction_publishes_notification(
    client: AsyncClient,
    auth_user,
    notifications,
) -> None:
    chat, user = await create_group_member(
        can_send_message=True,
        can_send_react=True,
    )
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="react",
    )
    auth_user(user)

    res = await client.post(
        f"/chat/{chat.id}/messages/{message.id}/reactions/add",
        json={"reaction": "👍"},
    )
    data = res.json()

    assert notifications[0]["action"] == NotificationAction.NEW_REACTION
    assert notifications[0]["chat_id"] == chat.id
    assert notifications[0]["data"]["id"] == data["id"]
    assert notifications[0]["data"]["chat_id"] == chat.id


async def test_delete_reaction_publishes_notification(
    client: AsyncClient,
    auth_user,
    notifications,
) -> None:
    chat, user = await create_group_member(
        can_send_message=True,
        can_send_react=True,
        can_manage_message=True,
    )
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="react",
    )
    reaction = await ReactionFactory.create(
        message_id=message.id,
        user_id=user.id,
    )
    auth_user(user)

    await client.delete(f"/chat/{chat.id}/messages/{message.id}/reactions/{reaction.id}/delete")

    assert notifications[0]["action"] == NotificationAction.DELETE_REACTION
    assert notifications[0]["chat_id"] == chat.id
    assert notifications[0]["data"] == {
        "id": reaction.id,
        "message_id": message.id,
        "chat_id": chat.id,
    }


async def test_banned_user_can_read_messages(
    client: AsyncClient,
    auth_user,
) -> None:
    chat, user = await create_group_member(
        can_send_message=True,
        is_banned=True,
    )
    await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="hello",
    )
    auth_user(user)

    res = await client.get(f"/chat/{chat.id}/messages/search")

    assert res.status_code == 200


async def test_banned_user_cannot_send_message(
    client: AsyncClient,
    auth_user,
) -> None:
    chat, user = await create_group_member(
        can_send_message=True,
        is_banned=True,
    )
    auth_user(user)

    res = await client.post(
        f"/chat/{chat.id}/messages/send",
        json={"content": "hello"},
    )

    assert res.status_code == 403


async def test_banned_user_cannot_update_message(
    client: AsyncClient,
    auth_user,
) -> None:
    chat, owner = await create_group_member(can_send_message=True, is_owner=True)
    banned = await add_group_member(chat, is_banned=True, can_manage_message=True)
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=owner.id,
        content="owner message",
    )
    auth_user(banned)

    res = await client.patch(
        f"/chat/{chat.id}/messages/{message.id}/update",
        json={"content": "banned update"},
    )

    assert res.status_code == 403


async def test_banned_user_cannot_delete_message(
    client: AsyncClient,
    auth_user,
) -> None:
    chat, owner = await create_group_member(can_send_message=True, is_owner=True)
    banned = await add_group_member(chat, is_banned=True, can_manage_message=True)
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=owner.id,
        content="owner message",
    )
    auth_user(banned)

    res = await client.delete(f"/chat/{chat.id}/messages/{message.id}/delete")

    assert res.status_code == 403


async def test_banned_user_cannot_add_reaction(
    client: AsyncClient,
    auth_user,
) -> None:
    chat, owner = await create_group_member(can_send_message=True, is_owner=True)
    banned = await add_group_member(chat, is_banned=True, can_send_react=True)
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=owner.id,
        content="owner message",
    )
    auth_user(banned)

    res = await client.post(
        f"/chat/{chat.id}/messages/{message.id}/reactions/add",
        json={"reaction": "👍"},
    )

    assert res.status_code == 403


async def test_banned_user_cannot_delete_reaction(
    client: AsyncClient,
    auth_user,
) -> None:
    chat, owner = await create_group_member(can_send_message=True, is_owner=True)
    banned = await add_group_member(
        chat,
        is_banned=True,
        can_manage_message=True,
        can_send_react=True,
    )
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=owner.id,
        content="owner message",
    )
    reaction = await ReactionFactory.create(
        message_id=message.id,
        user_id=banned.id,
    )
    auth_user(banned)

    res = await client.delete(
        f"/chat/{chat.id}/messages/{message.id}/reactions/{reaction.id}/delete"
    )

    assert res.status_code == 403


async def test_delete_message_removes_media_from_s3(
    client: AsyncClient,
    storage: S3Storage,
    auth_user,
) -> None:
    chat, user = await create_group_member(
        can_send_media=True,
        can_manage_message=True,
    )
    message = await MessageFactory.create(
        chat_id=chat.id,
        user_id=user.id,
        content="media",
    )
    key = f"message-{message.id}-1.jpg"
    await storage.upload(
        bucket=settings.s3.message_media,
        key=key,
        file=b"media",
    )
    await MediaRelationFactory.create(
        message_id=message.id,
        url=f"{settings.s3.url.rstrip('/')}/{settings.s3.message_media}/{key}",
    )
    auth_user(user)

    assert await storage.get(bucket=settings.s3.message_media, key=key) == b"media"

    deleted = await client.delete(f"/chat/{chat.id}/messages/{message.id}/delete")

    assert deleted.status_code == 200
    with pytest.raises(ClientError):
        await storage.get(bucket=settings.s3.message_media, key=key)
