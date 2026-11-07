from app.crud import ObjectSession, chat_direct_crud
from app.models import Chat, ChatDirect
from tests.factories import ChatDirectFactory, UserFactory


async def test_add_chat_direct(object_session: ObjectSession):
    first = await UserFactory.create()
    second = await UserFactory.create()

    result = await chat_direct_crud.add(
        object_session,
        user_id_one=second.id,
        user_id_two=first.id,
    )

    chat = await object_session.db.get(Chat, result.id)
    direct = await object_session.db.get(ChatDirect, result.id)

    assert result
    assert chat.type == "direct"
    assert direct.user_id_one in (first.id, second.id)
    assert direct.user_id_two in (first.id, second.id)


async def test_delete_chat_direct(object_session: ObjectSession):
    chat_group = await ChatDirectFactory.create()
    chat_id = chat_group.id

    await chat_direct_crud.delete(object_session, id=chat_id)

    chat = await object_session.db.get(Chat, chat_id)
    chat_group = await object_session.db.get(Chat, chat_group.id)

    assert not chat_group
    assert not chat
