from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Chat, Role, User
from tests.factories import (
    ChatFactory,
    ChatRelationshipsFactory,
    RoleFactory,
    UserFactory,
)


async def create_member(
    chat: Chat,
    is_owner: bool = False,
    can_manage_role: bool = False,
    is_banned: bool = False,
) -> tuple[User, Role]:
    role = await RoleFactory.create(chat_id=chat.id, can_manage_role=can_manage_role)
    user = await UserFactory.create()
    await ChatRelationshipsFactory.create(
        chat_id=chat.id,
        user=user,
        role_id=role.id,
        is_owner=is_owner,
        is_banned=is_banned,
    )
    return user, role


async def test_add_role_by_owner(session: AsyncSession, client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    owner, owner_role = await create_member(chat, is_owner=True)
    auth_user(owner)

    assert owner_role.can_manage_role is False

    res = await client.post(
        f"/chat/group/{chat.id}/role/add",
        json={"name": "moderator", "can_kick_members": True},
    )

    data = res.json()

    assert res.status_code == 200
    assert data["chat_id"] == chat.id
    assert data["name"] == "moderator"
    assert data["can_kick_members"] is True
    assert data["can_manage_role"] is False
    assert await session.get(Role, data["id"]) is not None


async def test_add_role_by_role_manager(client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    manager, _ = await create_member(chat, can_manage_role=True)
    auth_user(manager)

    res = await client.post(
        f"/chat/group/{chat.id}/role/add",
        json={"name": "moderator"},
    )

    assert res.status_code == 200
    assert res.json()["can_manage_role"] is False


async def test_add_role_forbidden_for_member(client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    member, _ = await create_member(chat)
    auth_user(member)

    res = await client.post(
        f"/chat/group/{chat.id}/role/add",
        json={"name": "moderator"},
    )

    assert res.status_code == 403


async def test_add_role_forbidden_for_not_chat_member(client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    user = await UserFactory.create()
    auth_user(user)

    res = await client.post(
        f"/chat/group/{chat.id}/role/add",
        json={"name": "moderator"},
    )

    assert res.status_code == 403


async def test_add_role_unknown_chat(client: AsyncClient, auth_user) -> None:
    user = await UserFactory.create()
    auth_user(user)

    res = await client.post(
        "/chat/group/999999/role/add",
        json={"name": "moderator"},
    )

    assert res.status_code == 403


async def test_add_role_forbidden_in_direct_chat(client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create()
    manager, _ = await create_member(chat, can_manage_role=True)
    auth_user(manager)

    res = await client.post(
        f"/chat/group/{chat.id}/role/add",
        json={"name": "moderator"},
    )

    assert res.status_code == 403


async def test_add_role_duplicate_name(client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    owner, _ = await create_member(chat, is_owner=True)
    await RoleFactory.create(chat_id=chat.id, name="moderator")
    auth_user(owner)

    res = await client.post(
        f"/chat/group/{chat.id}/role/add",
        json={"name": "moderator"},
    )

    assert res.status_code == 409


async def test_add_default_role_resets_previous_default(
    session: AsyncSession, client: AsyncClient, auth_user
) -> None:
    chat = await ChatFactory.create(type="group")
    owner, _ = await create_member(chat, is_owner=True)
    previous = await RoleFactory.create(chat_id=chat.id, is_default=True)
    auth_user(owner)

    res = await client.post(
        f"/chat/group/{chat.id}/role/add",
        json={"name": "new-default", "is_default": True},
    )

    await session.refresh(previous)

    assert res.status_code == 200
    assert previous.is_default is False


async def test_update_role_by_owner(session: AsyncSession, client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    owner, _ = await create_member(chat, is_owner=True)
    role = await RoleFactory.create(chat_id=chat.id, name="moderator")
    auth_user(owner)

    res = await client.patch(
        f"/chat/group/{chat.id}/role/{role.id}/update",
        json={"name": "mod", "can_send_message": True},
    )

    data = res.json()
    await session.refresh(role)

    assert res.status_code == 200
    assert data["name"] == "mod"
    assert data["can_send_message"] is True
    assert role.name == "mod"
    assert role.can_send_message is True


async def test_update_role_by_role_manager(client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    manager, _ = await create_member(chat, can_manage_role=True)
    role = await RoleFactory.create(chat_id=chat.id)
    auth_user(manager)

    res = await client.patch(
        f"/chat/group/{chat.id}/role/{role.id}/update",
        json={"can_send_media": True},
    )

    assert res.status_code == 200
    assert res.json()["can_send_media"] is True


async def test_update_role_forbidden_for_member(client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    member, _ = await create_member(chat)
    role = await RoleFactory.create(chat_id=chat.id)
    auth_user(member)

    res = await client.patch(
        f"/chat/group/{chat.id}/role/{role.id}/update",
        json={"name": "moderator"},
    )

    assert res.status_code == 403


async def test_update_role_not_found(client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    owner, _ = await create_member(chat, is_owner=True)
    auth_user(owner)

    res = await client.patch(
        f"/chat/group/{chat.id}/role/999999/update",
        json={"name": "moderator"},
    )

    assert res.status_code == 404


async def test_update_role_duplicate_name(client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    owner, _ = await create_member(chat, is_owner=True)
    await RoleFactory.create(chat_id=chat.id, name="owner-role")
    role = await RoleFactory.create(chat_id=chat.id, name="moderator")
    auth_user(owner)

    res = await client.patch(
        f"/chat/group/{chat.id}/role/{role.id}/update",
        json={"name": "owner-role"},
    )

    assert res.status_code == 409


async def test_delete_role_by_owner(session: AsyncSession, client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    owner, _ = await create_member(chat, is_owner=True)
    role = await RoleFactory.create(chat_id=chat.id)
    auth_user(owner)

    res = await client.delete(f"/chat/group/{chat.id}/role/{role.id}/delete")

    session.expunge_all()

    assert res.status_code == 200
    assert res.json()["success"] is True
    assert await session.get(Role, role.id) is None


async def test_delete_role_by_role_manager(client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    manager, _ = await create_member(chat, can_manage_role=True)
    role = await RoleFactory.create(chat_id=chat.id)
    auth_user(manager)

    res = await client.delete(f"/chat/group/{chat.id}/role/{role.id}/delete")

    assert res.status_code == 200


async def test_delete_role_forbidden_for_member(client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    member, _ = await create_member(chat)
    role = await RoleFactory.create(chat_id=chat.id)
    auth_user(member)

    res = await client.delete(f"/chat/group/{chat.id}/role/{role.id}/delete")

    assert res.status_code == 403


async def test_delete_role_in_use(client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    owner, _ = await create_member(chat, is_owner=True)
    role = await RoleFactory.create(chat_id=chat.id)
    member = await UserFactory.create()
    await ChatRelationshipsFactory.create(
        chat_id=chat.id,
        user_id=member.id,
        role_id=role.id,
    )
    auth_user(owner)

    res = await client.delete(f"/chat/group/{chat.id}/role/{role.id}/delete")

    assert res.status_code == 409


async def test_delete_default_role_forbidden(client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    owner, _ = await create_member(chat, is_owner=True)
    role = await RoleFactory.create(chat_id=chat.id, is_default=True)
    auth_user(owner)

    res = await client.delete(f"/chat/group/{chat.id}/role/{role.id}/delete")

    assert res.status_code == 409


async def test_delete_role_not_found(client: AsyncClient, auth_user) -> None:
    chat = await ChatFactory.create(type="group")
    owner, _ = await create_member(chat, is_owner=True)
    auth_user(owner)

    res = await client.delete(
        f"/chat/group/{chat.id}/role/999999/delete",
    )

    assert res.status_code == 404


async def test_banned_manager_cannot_add_role_but_can_read(
    client: AsyncClient,
    auth_user,
) -> None:
    chat = await ChatFactory.create(type="group")
    banned, _ = await create_member(
        chat,
        can_manage_role=True,
        is_banned=True,
    )
    auth_user(banned)

    add = await client.post(
        f"/chat/group/{chat.id}/role/add",
        json={"name": "banned-role"},
    )
    read = await client.get(f"/chat/group/{chat.id}/role/search")

    assert add.status_code == 403
    assert read.status_code == 200


async def test_banned_owner_can_add_role(
    client: AsyncClient,
    auth_user,
) -> None:
    chat = await ChatFactory.create(type="group")
    owner, _ = await create_member(
        chat,
        is_owner=True,
        is_banned=True,
    )
    auth_user(owner)

    res = await client.post(
        f"/chat/group/{chat.id}/role/add",
        json={"name": "owner-role"},
    )

    assert res.status_code == 200
