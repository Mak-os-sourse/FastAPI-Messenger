from app.crud import ObjectSession, chat_direct_crud
from app.models.chat_direct import ChatDirect
from tests.factories.chat_direct import ChatDirectFactory
from tests.factories.user import UserFactory


async def test_add_if_not_exists_chat(object_session: ObjectSession):
    user_one = await UserFactory.create()
    user_two = await UserFactory.create()
    chat = await chat_direct_crud.add_if_not_exists(
        object_session, user_id_one=user_one.id, user_id_two=user_two.id
    )

    data = await object_session.db.get(ChatDirect, chat.id)

    assert chat.id == data.id
    assert await object_session.redis.keys()


async def test_delete_by_user_id(object_session: ObjectSession):
    chat = await ChatDirectFactory.create()

    await chat_direct_crud.cache_crud.add(object_session.redis, chat.model_dump())

    await chat_direct_crud.delete_by_user_id(object_session, id=chat.id, user_id=chat.user_id_one)

    data = await object_session.db.get(ChatDirect, chat.id)

    assert not data
    assert not await object_session.redis.keys()
