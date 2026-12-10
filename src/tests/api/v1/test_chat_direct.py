from httpx import AsyncClient

from app.crud import ObjectSession
from app.models import Chat, ChatDirect
from app.services.notification_messages import notification_chat_registry
from tests.factories import ChatDirectFactory, ChatFactory, UserFactory


async def test_create_chat_direct(object_session: ObjectSession, client: AsyncClient, auth_user):
    user = await UserFactory.create()
    companion = await UserFactory.create()
    auth_user(user)

    res = await client.post(
        "/chat/direct/create",
        json={"companion_id": companion.id},
    )

    result = res.json()
    chat = await object_session.db.get(Chat, result["id"])

    assert res.status_code == 200
    assert result["user_id_one"] in (user.id, companion.id)
    assert result["user_id_two"] in (user.id, companion.id)
    assert chat.type == "direct"
    assert result["id"] in notification_chat_registry.get_chat_ids(user.id)
    assert result["id"] in notification_chat_registry.get_chat_ids(companion.id)


async def test_delete_chat_direct(object_session: ObjectSession, client: AsyncClient, auth_user):
    chat = await ChatFactory.create()
    user = await UserFactory.create()
    companion = await UserFactory.create()
    chat_direct = await ChatDirectFactory.create(
        id=chat.id,
        user_id_one=user.id,
        user_id_two=companion.id,
    )
    auth_user(user)

    res = await client.delete(f"/chat/direct/{chat.id}/delete")

    result = res.json()
    object_session.db.expunge_all()
    direct = await object_session.db.get(ChatDirect, chat_direct.id)
    chat = await object_session.db.get(Chat, chat.id)

    assert res.status_code == 200
    assert result["success"]
    assert direct is None
    assert chat is None


async def test_create_chat_direct_unknown_companion(client: AsyncClient, auth_user):
    user = await UserFactory.create()
    auth_user(user)

    res = await client.post(
        "/chat/direct/create",
        json={"companion_id": 999_999},
    )

    assert res.status_code == 404


async def test_delete_chat_direct_not_member(client: AsyncClient, auth_user):
    user = await UserFactory.create()
    first = await UserFactory.create()
    second = await UserFactory.create()
    chat = await ChatFactory.create()
    await ChatDirectFactory.create(
        id=chat.id,
        user_id_one=first.id,
        user_id_two=second.id,
    )
    auth_user(user)

    res = await client.delete(f"/chat/direct/{chat.id}/delete")

    assert res.status_code == 403


async def test_create_chat_direct_with_self(client: AsyncClient, auth_user):
    user = await UserFactory.create()
    auth_user(user)

    res = await client.post(
        "/chat/direct/create",
        json={"companion_id": user.id},
    )

    assert res.status_code == 409


async def test_create_chat_direct_duplicate(client: AsyncClient, auth_user):
    user = await UserFactory.create()
    companion = await UserFactory.create()
    auth_user(user)

    first = await client.post(
        "/chat/direct/create",
        json={"companion_id": companion.id},
    )
    second = await client.post(
        "/chat/direct/create",
        json={"companion_id": companion.id},
    )

    assert first.status_code == 200
    assert second.status_code == 409


async def test_create_chat_direct_duplicate_reverse(client: AsyncClient, auth_user):
    user = await UserFactory.create()
    companion = await UserFactory.create()
    auth_user(user)

    first = await client.post(
        "/chat/direct/create",
        json={"companion_id": companion.id},
    )

    auth_user(companion)
    second = await client.post(
        "/chat/direct/create",
        json={"companion_id": user.id},
    )

    assert first.status_code == 200
    assert second.status_code == 409
