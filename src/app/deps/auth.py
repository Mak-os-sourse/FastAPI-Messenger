from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWTError

from app.crud import ObjectSession, user_crud
from app.deps.session import get_object_session
from app.exc.auth import InvalidToken, WSInvalidToken
from app.models import User
from app.schemas.auth import WSToken
from app.services.security import black_list, token
from app.websocket.tools import WSDpends

security = HTTPBearer()


# slop, don`t work
async def ws_auth_user(
    ws_token: WSToken,
    session: ObjectSession = WSDpends(ObjectSession),
) -> User | None:
    try:
        data = token.decode(ws_token.token)

        if data:
            return await user_crud.get_one(session, id=data["id"])
        raise WSInvalidToken()
    except PyJWTError as e:
        raise WSInvalidToken() from e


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
