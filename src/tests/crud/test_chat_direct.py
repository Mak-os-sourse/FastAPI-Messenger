from sqlalchemy import func, select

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


async def test_get_for_user(object_session: ObjectSession):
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

    result = await chat_direct_crud.get_for_user(object_session, user.id)

    assert [item.id for item in result] == [direct.id]


async def test_add_on_conflict_does_not_leave_chat(object_session: ObjectSession):
    first = await UserFactory.create()
    second = await UserFactory.create()

    await chat_direct_crud.add(
        object_session,
        user_id_one=first.id,
        user_id_two=second.id,
    )
    chats_before = await object_session.db.scalar(select(func.count()).select_from(Chat))

    result = await chat_direct_crud.add_on_conflict_do_nothing(
        object_session,
        "unique_chat_direct",
        user_id_one=first.id,
        user_id_two=second.id,
    )
    chats_after = await object_session.db.scalar(select(func.count()).select_from(Chat))

    assert result is None
    assert chats_after == chats_before
