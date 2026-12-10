from app.crud import ObjectSession, chat_relationships_crud
from app.models import ChatRelationships
from tests.factories import ChatFactory, ChatRelationshipsFactory, RoleFactory


async def test_ban_chat_relationship(object_session: ObjectSession):
    relation = await ChatRelationshipsFactory.create()

    await chat_relationships_crud.set_ban(
        object_session,
        user_id=relation.user_id,
        chat_id=relation.chat_id,
        is_banned=True,
    )

    await object_session.db.refresh(relation)

    assert relation.is_banned is True


async def test_kick_chat_relationship(object_session: ObjectSession):
    relation = await ChatRelationshipsFactory.create()

    await chat_relationships_crud.kick(
        object_session,
        user_id=relation.user_id,
        chat_id=relation.chat_id,
    )

    object_session.db.expunge_all()

    assert await object_session.db.get(ChatRelationships, relation.id) is None


async def test_role_is_used(object_session: ObjectSession):
    chat = await ChatFactory.create(type="group")
    role = await RoleFactory.create(chat_id=chat.id)
    await ChatRelationshipsFactory.create(
        chat_id=role.chat_id,
        role_id=role.id,
    )
    other_role = await RoleFactory.create(chat_id=chat.id)

    assert await chat_relationships_crud.role_is_used(object_session, role.id) is True
    assert await chat_relationships_crud.role_is_used(object_session, other_role.id) is False


async def test_unban_chat_relationship(object_session: ObjectSession):
    relation = await ChatRelationshipsFactory.create(is_banned=True)

    await chat_relationships_crud.set_ban(
        object_session,
        user_id=relation.user_id,
        chat_id=relation.chat_id,
        is_banned=False,
    )

    await object_session.db.refresh(relation)

    assert relation.is_banned is False
