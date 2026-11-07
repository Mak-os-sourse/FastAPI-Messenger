import pytest

from app.crud import ObjectSession
from app.deps.user import get_user
from app.exc.user import UserNotFound
from tests.factories import UserFactory


async def test_get_user(object_session: ObjectSession):
    user = await UserFactory.create()

    result = await get_user(user_id=user.id, session=object_session)

    assert result.id == user.id
    assert result.username == user.username


async def test_get_user_raises_when_user_is_missing(object_session: ObjectSession):
    with pytest.raises(UserNotFound):
        await get_user(user_id=1, session=object_session)
