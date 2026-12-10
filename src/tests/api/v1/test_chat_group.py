from io import BytesIO

from httpx import AsyncClient
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app.aws import S3Storage
from app.core.settings import settings
from app.crud import ObjectSession, chat_relationships_crud
from app.models import ChatGroup
from app.services.notification_messages import notification_chat_registry
from tests.factories import (
    ChatGroupFactory,
    ChatRelationshipsFactory,
    UserFactory,
)
from tests.fake import fake


async def test_create_chat_group(object_session: ObjectSession, client: AsyncClient, auth_user):
    user = await UserFactory.create()
    auth_user(user)

    res = await client.post(
        "/chat/group/create",
        json={"name": fake.name(), "type": "public"},
    )

    result = res.json()

    data = await chat_relationships_crud.get_one(
        object_session, user_id=user.id, chat_id=result["id"]
    )

    assert res.status_code == 200
    assert result["type"] == "public"
    assert result["image"] is None
    assert data is not None
    assert result["id"] in notification_chat_registry.get_chat_ids(user.id)


async def test_update_chat_group(client: AsyncClient, auth_user):
    new_name = fake.name()
    chat = await ChatGroupFactory.create()
    relation = await ChatRelationshipsFactory.create(is_owner=True, chat_id=chat.id)
    auth_user(relation.user)

    res = await client.patch(
        f"/chat/group/{relation.chat_id}/update",
        json={"name": new_name},
    )

    result = res.json()

    assert res.status_code == 200
    assert result["name"] == new_name


async def test_update_chat_group_error_not_admin(client: AsyncClient, auth_user):
    new_name = fake.name()
    chat = await ChatRelationshipsFactory.create(is_owner=False)
    await ChatGroupFactory.create(id=chat.chat_id)
    auth_user(chat.user)

    res = await client.patch(
        f"/chat/group/{chat.chat_id}/update",
        json={"name": new_name},
    )

    assert res.status_code == 403


async def test_chat_update_avatar(client: AsyncClient, storage: S3Storage, auth_user):
    format = settings.file.base_image_format
    chat_group = await ChatGroupFactory.create()
    chat_relation = await ChatRelationshipsFactory.create(is_owner=True, chat_id=chat_group.id)
    auth_user(chat_relation.user)
    buff = BytesIO()
    image = Image.new("RGB", (1, 1))
    image.save(buff, "JPEG")

    files = {"image": ("test.jpeg", buff, "image/jpeg")}
    res = await client.put(
        f"/chat/group/{chat_relation.chat_id}/avatar/update",
        files=files,
    )
    result = res.json()

    content = await storage.get(
        bucket=settings.s3.chat_bucket,
        key=f"avatar-{chat_relation.chat_id}.{format}",
    )

    assert res.status_code == 200
    assert chat_group is not None
    assert result["success"]
    assert content


async def test_delete_chat_group(session: AsyncSession, client: AsyncClient, auth_user):
    chat = await ChatRelationshipsFactory.create(is_owner=True)
    auth_user(chat.user)

    res = await client.delete(f"/chat/group/{chat.chat_id}/delete")

    result = res.json()
    data = await session.get(ChatGroup, chat.chat_id)

    assert res.status_code == 200
    assert result["success"]
    assert data is None


async def test_create_chat_group_unauthorized(client: AsyncClient):
    res = await client.post(
        "/chat/group/create",
        json={"name": fake.name(), "type": "public", "admin_only": False},
    )

    assert res.status_code == 401


async def test_delete_chat_group_not_owner(client: AsyncClient, auth_user):
    owner_relation = await ChatRelationshipsFactory.create(is_owner=True)
    await ChatGroupFactory.create(id=owner_relation.chat_id)
    member_relation = await ChatRelationshipsFactory.create(
        chat_id=owner_relation.chat_id,
        is_owner=False,
    )
    auth_user(member_relation.user)

    res = await client.delete(
        f"/chat/group/{owner_relation.chat_id}/delete",
    )

    assert res.status_code == 403


async def test_created_group_owner_can_update(client: AsyncClient, auth_user):
    user = await UserFactory.create()
    auth_user(user)

    created = await client.post(
        "/chat/group/create",
        json={"name": fake.name(), "type": "public", "admin_only": False},
    )
    chat_id = created.json()["id"]

    res = await client.patch(
        f"/chat/group/{chat_id}/update",
        json={"name": fake.name()},
    )

    assert created.status_code == 200
    assert res.status_code == 200


async def test_banned_user_cannot_update_chat_group(
    client: AsyncClient,
    auth_user,
) -> None:
    chat = await ChatGroupFactory.create()
    relation = await ChatRelationshipsFactory.create(
        chat_id=chat.id,
        is_banned=True,
    )
    auth_user(relation.user)

    res = await client.patch(
        f"/chat/group/{chat.id}/update",
        json={"name": "banned update"},
    )

    assert res.status_code == 403


async def test_banned_owner_can_delete_chat_group(
    client: AsyncClient,
    auth_user,
) -> None:
    chat = await ChatGroupFactory.create()
    owner = await ChatRelationshipsFactory.create(
        chat_id=chat.id,
        is_owner=True,
        is_banned=True,
    )
    auth_user(owner.user)

    res = await client.delete(f"/chat/group/{chat.id}/delete")

    assert res.status_code == 200
