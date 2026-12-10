from fastapi import Depends, Query, WebSocketException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWTError

from app.crud import ObjectSession, user_crud
from app.deps.session import get_object_session
from app.exc.auth import InvalidToken
from app.models import User
from app.services.security import black_list, token

security = HTTPBearer()


async def ws_auth_user(
    token_value: str = Query(alias="token"),
    session: ObjectSession = Depends(get_object_session),
) -> User:
    access_data, _ = await black_list.get(session.redis, access=token_value)
    if access_data:
        raise WebSocketException(status.WS_1008_POLICY_VIOLATION)

    try:
        data = token.decode(token_value)
    except PyJWTError as e:
        raise WebSocketException(status.WS_1008_POLICY_VIOLATION) from e

    if not data:
        raise WebSocketException(status.WS_1008_POLICY_VIOLATION)

    user = await user_crud.get_one(session, id=data["id"])
    if not user:
        raise WebSocketException(status.WS_1008_POLICY_VIOLATION)
    return user


async def auth_user(
    session: ObjectSession = Depends(get_object_session),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> User:
    access_data, _ = await black_list.get(session.redis, credentials.credentials)
    if access_data:
        raise InvalidToken()

    try:
        data = token.decode(credentials.credentials)

        if not data:
            raise InvalidToken()
        user = await user_crud.get_one(session, id=data["id"])
        if not user:
            raise InvalidToken()
        return user
    except PyJWTError as e:
        raise InvalidToken() from e
