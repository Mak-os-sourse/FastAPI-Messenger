from app.crud import ObjectSession, chat_group_crud
from app.models import Chat
from tests.factories import ChatGroupFactory


async def test_add_chat_direct(object_session: ObjectSession):
    result = await chat_group_crud.add(
        object_session,
        type="public",
        name="Test Group",
    )

    data = await object_session.db.get(Chat, result.id)

    assert data.id == result.id
    assert data.type == "group"


async def test_delete_chat_direct(object_session: ObjectSession):
    chat_group = await ChatGroupFactory.create()
    chat_id = chat_group.id

    await chat_group_crud.delete(object_session, id=chat_id)

    chat = await object_session.db.get(Chat, chat_id)
    chat_group = await object_session.db.get(Chat, chat_group.id)

    assert not chat_group
    assert not chat
