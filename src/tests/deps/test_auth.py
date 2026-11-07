import pytest
from fastapi.security import HTTPAuthorizationCredentials

from app.crud import ObjectSession, user_crud
from app.deps.auth import auth_user
from app.exc.auth import InvalidToken
from app.services.security import black_list, token
from tests.factories import UserFactory


async def test_auth_user(object_session: ObjectSession):
    user = await UserFactory.create()
    _, access = token.create_tokens(user.id, user.username, user.email)
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=access)

    result = await auth_user(session=object_session, credentials=credentials)

    assert result is not None
    assert result.id == user.id


async def test_auth_user_blacklisted_token(object_session: ObjectSession):
    user = await UserFactory.create()
    _, access = token.create_tokens(user.id, user.username, user.email)
    await black_list.set(object_session.redis, access=access)
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=access)

    with pytest.raises(InvalidToken):
        await auth_user(session=object_session, credentials=credentials)


async def test_auth_user_bad_token(object_session: ObjectSession):
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid-token")

    with pytest.raises(InvalidToken):
        await auth_user(session=object_session, credentials=credentials)


async def test_auth_user_deleted_user(object_session: ObjectSession):
    user = await UserFactory.create()
    _, access = token.create_tokens(user.id, user.username, user.email)
    await user_crud.delete(object_session, id=user.id)
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=access)

    with pytest.raises(InvalidToken):
        await auth_user(session=object_session, credentials=credentials)
