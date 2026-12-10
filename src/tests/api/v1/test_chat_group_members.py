from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import ObjectSession, chat_relationships_crud, invitation_crud
from app.models import Chat, ChatRelationships, Invitation
from app.services.notification_messages import notification_chat_registry
from tests.factories import (
    ChatGroupFactory,
    ChatRelationshipsFactory,
    InvitationFactory,
    RoleFactory,
    UserFactory,
)


async def test_join_public_chat_group(
    object_session: ObjectSession, client: AsyncClient, auth_user
):
    user = await UserFactory.create()
    chat = await ChatRelationshipsFactory.create(is_owner=True)
    await ChatGroupFactory.create(id=chat.chat_id, type="public")
    auth_user(user)

    res = await client.post("/chat/group/members/join", json={"chat_id": chat.chat_id})

    result = res.json()

    data = await chat_relationships_crud.get_one(object_session, user_id=user.id)

    assert res.status_code == 200
    assert result["success"]
    assert data is not None
    assert chat.chat_id in notification_chat_registry.get_chat_ids(user.id)


async def test_join_private_chat_group(
    object_session: ObjectSession, client: AsyncClient, auth_user
):
    user = await UserFactory.create()
    chat = await ChatRelationshipsFactory.create(is_owner=True)
    await ChatGroupFactory.create(id=chat.chat_id, type="private")
    auth_user(user)

    res = await client.post("/chat/group/members/join", json={"chat_id": chat.chat_id})

    result = res.json()

    data = await chat_relationships_crud.get_one(object_session, user_id=user.id)
    invitation = await invitation_crud.get_one(
        object_session,
        chat_id=chat.chat_id,
        user_id=user.id,
    )

    assert res.status_code == 200
    assert result["success"]
    assert data is None
    assert invitation is not None


async def test_accept_join_chat_group(
    object_session: ObjectSession, client: AsyncClient, auth_user
):
    chat_relation = await ChatRelationshipsFactory.create(is_owner=True)
    role = await RoleFactory.create(chat_id=chat_relation.chat_id)
    await ChatGroupFactory.create(id=chat_relation.chat_id, type="private")
    invitation = await InvitationFactory.create(chat_id=chat_relation.chat_id)
    auth_user(chat_relation.user)

    res = await client.post(
        f"/chat/group/members/{chat_relation.chat_id}/accept-join",
        json={"invitation_id": invitation.id, "role_id": role.id},
    )

    result = res.json()

    data = await chat_relationships_crud.get_one(object_session, user_id=invitation.user_id)

    assert res.status_code == 200
    assert result["success"]
    assert data is not None
    assert data.role_id == role.id
    assert chat_relation.chat_id in notification_chat_registry.get_chat_ids(invitation.user_id)


async def test_leave_chat_group(session: AsyncSession, client: AsyncClient, auth_user):
    chat = await ChatRelationshipsFactory.create(is_owner=False)
    auth_user(chat.user)

    res = await client.post(
        f"/chat/group/members/{chat.chat_id}/leave",
    )

    data = await session.get(ChatRelationships, chat.id)
    result = res.json()

    assert res.status_code == 200
    assert result["success"]
    assert data is None


async def test_join_unknown_chat(client: AsyncClient, auth_user):
    user = await UserFactory.create()
    auth_user(user)

    res = await client.post(
        "/chat/group/members/join",
        json={"chat_id": 999_999},
    )

    assert res.status_code == 404


async def test_accept_join_unknown_invitation(client: AsyncClient, auth_user):
    owner = await ChatRelationshipsFactory.create(is_owner=True)
    role = await RoleFactory.create(chat_id=owner.chat_id)
    auth_user(owner.user)

    res = await client.post(
        f"/chat/group/members/{owner.chat_id}/accept-join",
        json={"invitation_id": 999_999, "role_id": role.id},
    )

    assert res.status_code == 404


async def test_accept_join_unknown_role(client: AsyncClient, auth_user):
    owner = await ChatRelationshipsFactory.create(is_owner=True)
    invitation = await InvitationFactory.create(chat_id=owner.chat_id)
    auth_user(owner.user)

    res = await client.post(
        f"/chat/group/members/{owner.chat_id}/accept-join",
        json={"invitation_id": invitation.id, "role_id": 999_999},
    )

    assert res.status_code == 404


async def test_join_public_chat_group_twice(
    object_session: ObjectSession, client: AsyncClient, auth_user
):
    user = await UserFactory.create()
    owner = await ChatRelationshipsFactory.create(is_owner=True)
    await ChatGroupFactory.create(id=owner.chat_id, type="public")
    auth_user(user)

    first = await client.post(
        "/chat/group/members/join",
        json={"chat_id": owner.chat_id},
    )
    second = await client.post(
        "/chat/group/members/join",
        json={"chat_id": owner.chat_id},
    )

    assert first.status_code == 200
    assert second.status_code == 409


async def test_join_private_chat_group_twice_creates_one_invitation(
    session: AsyncSession, client: AsyncClient, auth_user
):
    user = await UserFactory.create()
    owner = await ChatRelationshipsFactory.create(is_owner=True)
    await ChatGroupFactory.create(id=owner.chat_id, type="private")
    auth_user(user)

    first = await client.post(
        "/chat/group/members/join",
        json={"chat_id": owner.chat_id},
    )
    second = await client.post(
        "/chat/group/members/join",
        json={"chat_id": owner.chat_id},
    )
    invitations = await session.scalars(
        select(Invitation).where(
            Invitation.chat_id == owner.chat_id,
            Invitation.user_id == user.id,
        )
    )

    assert first.status_code == 200
    assert second.status_code == 409
    assert len(invitations.all()) == 1


async def test_accept_join_deletes_invitation(
    object_session: ObjectSession, client: AsyncClient, auth_user
):
    owner = await ChatRelationshipsFactory.create(is_owner=True)
    role = await RoleFactory.create(chat_id=owner.chat_id)
    invitation = await InvitationFactory.create(chat_id=owner.chat_id)
    auth_user(owner.user)

    res = await client.post(
        f"/chat/group/members/{owner.chat_id}/accept-join",
        json={"invitation_id": invitation.id, "role_id": role.id},
    )
    stored = await invitation_crud.get_one(object_session, id=invitation.id)

    assert res.status_code == 200
    assert stored is None


async def test_accept_join_twice(client: AsyncClient, auth_user):
    owner = await ChatRelationshipsFactory.create(is_owner=True)
    role = await RoleFactory.create(chat_id=owner.chat_id)
    invitation = await InvitationFactory.create(chat_id=owner.chat_id)
    auth_user(owner.user)

    first = await client.post(
        f"/chat/group/members/{owner.chat_id}/accept-join",
        json={"invitation_id": invitation.id, "role_id": role.id},
    )
    second = await client.post(
        f"/chat/group/members/{owner.chat_id}/accept-join",
        json={"invitation_id": invitation.id, "role_id": role.id},
    )

    assert first.status_code == 200
    assert second.status_code == 404


async def test_accept_join_role_from_other_chat(client: AsyncClient, auth_user):
    owner = await ChatRelationshipsFactory.create(is_owner=True)
    other_owner = await ChatRelationshipsFactory.create(is_owner=True)
    role = await RoleFactory.create(chat_id=other_owner.chat_id)
    invitation = await InvitationFactory.create(chat_id=owner.chat_id)
    auth_user(owner.user)

    res = await client.post(
        f"/chat/group/members/{owner.chat_id}/accept-join",
        json={"invitation_id": invitation.id, "role_id": role.id},
    )

    assert res.status_code == 404


async def test_accept_join_invitation_from_other_chat(client: AsyncClient, auth_user):
    owner = await ChatRelationshipsFactory.create(is_owner=True)
    other_owner = await ChatRelationshipsFactory.create(is_owner=True)
    role = await RoleFactory.create(chat_id=owner.chat_id)
    invitation = await InvitationFactory.create(chat_id=other_owner.chat_id)
    auth_user(owner.user)

    res = await client.post(
        f"/chat/group/members/{owner.chat_id}/accept-join",
        json={"invitation_id": invitation.id, "role_id": role.id},
    )

    assert res.status_code == 404


async def test_leave_chat_group_owner_forbidden(client: AsyncClient, auth_user):
    owner = await ChatRelationshipsFactory.create(is_owner=True)
    auth_user(owner.user)

    res = await client.post(
        f"/chat/group/members/{owner.chat_id}/leave",
    )

    assert res.status_code == 403


async def test_ban_member_by_owner(session: AsyncSession, client: AsyncClient, auth_user):
    owner = await ChatRelationshipsFactory.create(is_owner=True)
    member = await ChatRelationshipsFactory.create(
        chat_id=owner.chat_id,
        is_owner=False,
    )
    auth_user(owner.user)

    res = await client.post(
        f"/chat/group/members/{owner.chat_id}/ban",
        json={"user_id": member.user_id},
    )

    await session.refresh(owner)
    await session.refresh(member)
    print(res.json())
    assert res.status_code == 200
    assert owner.is_banned is False
    assert member.is_banned is True


async def test_kick_member_by_owner(session: AsyncSession, client: AsyncClient, auth_user):
    owner = await ChatRelationshipsFactory.create(is_owner=True)
    member = await ChatRelationshipsFactory.create(
        chat_id=owner.chat_id,
        is_owner=False,
    )
    member_id = member.id
    auth_user(owner.user)

    res = await client.post(
        f"/chat/group/members/{owner.chat_id}/kick",
        json={"user_id": member.user_id},
    )

    session.expunge_all()

    assert res.status_code == 200
    assert await session.get(ChatRelationships, owner.id) is not None
    assert await session.get(ChatRelationships, member_id) is None


async def test_invitation_factory_creates_group_chat(session: AsyncSession):
    invitation = await InvitationFactory.create()

    chat = await session.get(Chat, invitation.chat_id)

    assert chat is not None
    assert chat.type == "group"


async def test_banned_user_cannot_leave_chat(client: AsyncClient, auth_user):
    relation = await ChatRelationshipsFactory.create(is_banned=True)
    auth_user(relation.user)

    res = await client.post(f"/chat/group/members/{relation.chat_id}/leave")

    assert res.status_code == 403


async def test_owner_cannot_be_banned(
    session: AsyncSession,
    client: AsyncClient,
    auth_user,
):
    owner = await ChatRelationshipsFactory.create(is_owner=True)
    manager_role = await RoleFactory.create(
        chat_id=owner.chat_id,
        can_ban_members=True,
    )
    manager = await UserFactory.create()
    await ChatRelationshipsFactory.create(
        chat_id=owner.chat_id,
        user=manager,
        role_id=manager_role.id,
    )
    auth_user(manager)

    res = await client.post(
        f"/chat/group/members/{owner.chat_id}/ban",
        json={"user_id": owner.user_id},
    )

    await session.refresh(owner)

    assert res.status_code == 403
    assert owner.is_banned is False


async def test_unban_member_by_owner(
    session: AsyncSession,
    client: AsyncClient,
    auth_user,
):
    owner = await ChatRelationshipsFactory.create(is_owner=True)
    member = await ChatRelationshipsFactory.create(chat_id=owner.chat_id)
    auth_user(owner.user)

    banned = await client.post(
        f"/chat/group/members/{owner.chat_id}/ban",
        json={"user_id": member.user_id},
    )
    await session.refresh(member)
    assert banned.status_code == 200
    assert member.is_banned is True

    unbanned = await client.post(
        f"/chat/group/members/{owner.chat_id}/unban",
        json={"user_id": member.user_id},
    )
    await session.refresh(member)

    assert unbanned.status_code == 200
    assert member.is_banned is False


async def test_unban_member_requires_permission(
    client: AsyncClient,
    auth_user,
):
    owner = await ChatRelationshipsFactory.create(is_owner=True)
    member = await ChatRelationshipsFactory.create(
        chat_id=owner.chat_id,
        is_banned=True,
    )
    auth_user(member.user)

    res = await client.post(
        f"/chat/group/members/{owner.chat_id}/unban",
        json={"user_id": member.user_id},
    )

    assert res.status_code == 403


async def test_unban_unknown_member(
    client: AsyncClient,
    auth_user,
):
    owner = await ChatRelationshipsFactory.create(is_owner=True)
    auth_user(owner.user)

    res = await client.post(
        f"/chat/group/members/{owner.chat_id}/unban",
        json={"user_id": 999999},
    )

    assert res.status_code == 403
