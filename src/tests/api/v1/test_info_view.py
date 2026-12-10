import pytest
from httpx import AsyncClient

from app.crud import ObjectSession, message_crud
from app.main import app
from tests.factories import (
    ChatDirectFactory,
    ChatGroupFactory,
    ChatRelationshipsFactory,
    MediaRelationFactory,
    ReactionFactory,
    RoleFactory,
    UserFactory,
)


async def test_message_info_get_and_search(
    client: AsyncClient,
    object_session: ObjectSession,
    auth_user,
) -> None:
    relation = await ChatRelationshipsFactory.create(is_owner=True)
    other_relation = await ChatRelationshipsFactory.create(is_owner=True)
    await message_crud.add(
        object_session,
        chat_id=relation.chat_id,
        user_id=relation.user_id,
        content="find me",
    )
    await message_crud.add(
        object_session,
        chat_id=other_relation.chat_id,
        user_id=other_relation.user_id,
        content="find me",
    )
    auth_user(relation.user)

    res = await client.get(
        f"/chat/{relation.chat_id}/messages/get",
        params={"content": "find me"},
    )
    data = res.json()

    assert res.status_code == 200
    assert data["chat_id"] == relation.chat_id

    res = await client.get(
        f"/chat/{relation.chat_id}/messages/search",
        params={"content": "find me"},
    )
    data = res.json()

    assert res.status_code == 200
    assert data["count"] == 1
    assert data["results"][0]["chat_id"] == relation.chat_id


async def test_message_info_requires_auth(client: AsyncClient) -> None:
    res = await client.get("/chat/1/messages/search")

    assert res.status_code == 401


async def test_message_info_get_with_reaction_and_media(
    client: AsyncClient,
    object_session: ObjectSession,
    auth_user,
) -> None:
    relation = await ChatRelationshipsFactory.create(is_owner=True)
    message = await message_crud.add(
        object_session,
        chat_id=relation.chat_id,
        user_id=relation.user_id,
        content="find me",
    )
    await ReactionFactory.create(message_id=message.id, user_id=relation.user_id)
    await MediaRelationFactory.create(
        message_id=message.id,
        url="http://example.com/media.jpg",
    )
    object_session.db.expunge_all()
    auth_user(relation.user)

    res = await client.get(
        f"/chat/{relation.chat_id}/messages/get",
        params={"id": message.id},
    )
    data = res.json()

    assert res.status_code == 200
    assert data["reactions"][0]["reaction"] == "👍"
    assert data["media_relation"][0]["url"] == "http://example.com/media.jpg"


async def test_message_info_get_without_filters_returns_none(
    client: AsyncClient,
    auth_user,
) -> None:
    relation = await ChatRelationshipsFactory.create(is_owner=True)
    auth_user(relation.user)

    res = await client.get(f"/chat/{relation.chat_id}/messages/get")

    assert res.status_code == 200
    assert res.json() is None


async def test_role_info_get_and_search(
    client: AsyncClient,
    auth_user,
) -> None:
    group = await ChatGroupFactory.create()
    other_group = await ChatGroupFactory.create()
    relation = await ChatRelationshipsFactory.create(chat_id=group.id, is_owner=True)
    await RoleFactory.create(chat_id=group.id, name="moderator")
    await RoleFactory.create(chat_id=other_group.id, name="moderator")
    auth_user(relation.user)

    res = await client.get(
        f"/chat/group/{group.id}/role/get",
        params={"name": "moderator"},
    )
    data = res.json()

    assert res.status_code == 200
    assert data["chat_id"] == group.id

    res = await client.get(
        f"/chat/group/{group.id}/role/search",
        params={"name": "moderator"},
    )
    data = res.json()

    assert res.status_code == 200
    assert data["count"] == 1
    assert data["results"][0]["chat_id"] == group.id


async def test_role_info_requires_auth(client: AsyncClient) -> None:
    group = await ChatGroupFactory.create()

    res = await client.get(f"/chat/group/{group.id}/role/search")

    assert res.status_code == 401


async def test_role_info_requires_membership(
    client: AsyncClient,
    auth_user,
) -> None:
    group = await ChatGroupFactory.create()
    outsider = await UserFactory.create()
    auth_user(outsider)

    res = await client.get(f"/chat/group/{group.id}/role/search")

    assert res.status_code == 403


async def test_chat_group_info_get_and_search(client: AsyncClient) -> None:
    group = await ChatGroupFactory.create(name="searchable-group")

    res = await client.get("/chat/group/get", params={"id": group.id})
    data = res.json()

    assert res.status_code == 200
    assert data["id"] == group.id
    assert data["name"] == "searchable-group"

    res = await client.get(
        "/chat/group/search",
        params={"name": "searchable-group"},
    )
    data = res.json()

    assert res.status_code == 200
    assert data["count"] == 1
    assert data["results"][0]["id"] == group.id


async def test_chat_direct_info_get_and_search(
    client: AsyncClient,
    auth_user,
) -> None:
    user = await UserFactory.create()
    companion = await UserFactory.create()
    direct = await ChatDirectFactory.create(
        user_id_one=min(user.id, companion.id),
        user_id_two=max(user.id, companion.id),
    )
    auth_user(user)

    res = await client.get("/chat/direct/get", params={"id": direct.id})
    data = res.json()

    assert res.status_code == 200
    assert data["id"] == direct.id

    res = await client.get("/chat/direct/search")
    data = res.json()

    assert res.status_code == 200
    assert data["count"] == 1
    assert data["results"][0]["id"] == direct.id


async def test_chat_direct_info_requires_auth(client: AsyncClient) -> None:
    res = await client.get("/chat/direct/search")

    assert res.status_code == 401


async def test_chat_direct_info_search_only_participant_chats(
    client: AsyncClient,
    auth_user,
) -> None:
    user = await UserFactory.create()
    companion = await UserFactory.create()
    outsider = await UserFactory.create()
    other = await UserFactory.create()
    direct = await ChatDirectFactory.create(
        user_id_one=min(user.id, companion.id),
        user_id_two=max(user.id, companion.id),
    )
    await ChatDirectFactory.create(
        user_id_one=min(outsider.id, other.id),
        user_id_two=max(outsider.id, other.id),
    )
    auth_user(user)

    res = await client.get("/chat/direct/search")
    data = res.json()

    assert res.status_code == 200
    assert data["count"] == 1
    assert data["results"][0]["id"] == direct.id


async def test_chat_direct_info_get_rejects_non_participant(
    client: AsyncClient,
    auth_user,
) -> None:
    user = await UserFactory.create()
    companion = await UserFactory.create()
    outsider = await UserFactory.create()
    direct = await ChatDirectFactory.create(
        user_id_one=min(user.id, companion.id),
        user_id_two=max(user.id, companion.id),
    )
    auth_user(outsider)

    res = await client.get("/chat/direct/get", params={"id": direct.id})

    assert res.status_code == 200
    assert res.json() is None


async def test_chat_relation_info_get_and_search(
    client: AsyncClient,
    auth_user,
) -> None:
    relation = await ChatRelationshipsFactory.create(is_owner=True)
    await ChatGroupFactory.create(id=relation.chat_id, type="public")
    await ChatRelationshipsFactory.create(is_owner=True)
    auth_user(relation.user)

    res = await client.get(
        f"/chat/group/members/{relation.chat_id}/get",
        params={"user_id": relation.user_id},
    )
    data = res.json()

    assert res.status_code == 200
    assert data["chat_id"] == relation.chat_id
    assert data["user_id"] == relation.user_id

    res = await client.get(f"/chat/group/members/{relation.chat_id}/search")
    data = res.json()

    assert res.status_code == 200
    assert data["count"] == 1
    assert data["results"][0]["chat_id"] == relation.chat_id


@pytest.mark.parametrize(
    "path",
    [
        "/chat/{chat_id}/messages/get",
        "/chat/group/{chat_id}/role/search",
        "/chat/group/members/{chat_id}/get",
    ],
)
def test_chat_scoped_info_view_has_chat_id_path(path: str) -> None:
    schema = app.openapi()
    parameters = schema["paths"][path]["get"]["parameters"]

    assert any(
        parameter["name"] == "chat_id" and parameter["in"] == "path" for parameter in parameters
    )


@pytest.mark.parametrize(
    "path",
    [
        "/user/get",
        "/chat/group/get",
        "/chat/direct/search",
    ],
)
def test_unscoped_info_view_has_no_chat_id_path(path: str) -> None:
    schema = app.openapi()
    parameters = schema["paths"][path]["get"]["parameters"]

    assert all(
        not (parameter["name"] == "chat_id" and parameter["in"] == "path")
        for parameter in parameters
    )


async def test_chat_members_requires_auth(client: AsyncClient) -> None:
    group = await ChatGroupFactory.create(type="public")

    res = await client.get(f"/chat/group/members/{group.id}/search")

    assert res.status_code == 401


async def test_chat_members_public_group_allows_member(
    client: AsyncClient,
    auth_user,
) -> None:
    group = await ChatGroupFactory.create(type="public")
    member = await ChatRelationshipsFactory.create(chat_id=group.id, is_owner=True)
    auth_user(member.user)

    res = await client.get(f"/chat/group/members/{group.id}/search")

    assert res.status_code == 200


async def test_chat_members_public_group_forbids_non_member(
    client: AsyncClient,
    auth_user,
) -> None:
    group = await ChatGroupFactory.create(type="public")
    await ChatRelationshipsFactory.create(chat_id=group.id, is_owner=True)
    outsider = await UserFactory.create()
    auth_user(outsider)

    res = await client.get(f"/chat/group/members/{group.id}/search")

    assert res.status_code == 404


async def test_chat_members_private_group_allows_owner(
    client: AsyncClient,
    auth_user,
) -> None:
    group = await ChatGroupFactory.create(type="private")
    owner = await ChatRelationshipsFactory.create(chat_id=group.id, is_owner=True)
    auth_user(owner.user)

    res = await client.get(
        f"/chat/group/members/{group.id}/get",
        params={"user_id": owner.user_id},
    )

    assert res.status_code == 200


async def test_chat_members_private_group_allows_member_manager(
    client: AsyncClient,
    auth_user,
) -> None:
    group = await ChatGroupFactory.create(type="private")
    await ChatRelationshipsFactory.create(chat_id=group.id, is_owner=True)
    manager_role = await RoleFactory.create(chat_id=group.id, can_kick_members=True)
    manager = await UserFactory.create()
    await ChatRelationshipsFactory.create(
        chat_id=group.id,
        user=manager,
        role_id=manager_role.id,
    )
    auth_user(manager)

    res = await client.get(f"/chat/group/members/{group.id}/search")

    assert res.status_code == 200


async def test_chat_members_private_group_forbids_member(
    client: AsyncClient,
    auth_user,
) -> None:
    group = await ChatGroupFactory.create(type="private")
    await ChatRelationshipsFactory.create(chat_id=group.id, is_owner=True)
    member = await UserFactory.create()
    await ChatRelationshipsFactory.create(chat_id=group.id, user=member)
    auth_user(member)

    res = await client.get(f"/chat/group/members/{group.id}/search")

    assert res.status_code == 403


async def test_chat_members_private_group_forbids_non_member(
    client: AsyncClient,
    auth_user,
) -> None:
    group = await ChatGroupFactory.create(type="private")
    await ChatRelationshipsFactory.create(chat_id=group.id, is_owner=True)
    outsider = await UserFactory.create()
    auth_user(outsider)

    res = await client.get(f"/chat/group/members/{group.id}/search")

    assert res.status_code == 404


async def test_chat_members_direct_chat_not_found(
    client: AsyncClient,
    auth_user,
) -> None:
    direct = await ChatDirectFactory.create()
    user = await UserFactory.create()
    auth_user(user)

    res = await client.get(f"/chat/group/members/{direct.id}/search")

    assert res.status_code == 404
