from app.crud.chat_relationships import chat_relationships_crud
from app.crud.object import ObjectSession
from app.models.chat_relationships import ChatRelationships
from tests.factories.chat_relationships import ChatRelationshipsFactory


async def test_extended_rights_chat(object_session: ObjectSession):
    chat = await ChatRelationshipsFactory.create()

    await chat_relationships_crud.extended_rights(
        object_session,
        user_id=chat.user_id,
        chat_id=chat.chat_id,
    )

    assert chat.is_admin


async def test_leave_chat(object_session: ObjectSession):
    chat = await ChatRelationshipsFactory.create()

    await chat_relationships_crud.leave(object_session, user_id=chat.user_id, chat_id=chat.chat_id)

    data = await object_session.db.get(ChatRelationships, chat.id)

    assert data is None
