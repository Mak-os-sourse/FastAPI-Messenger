from fastapi import Depends, Query

from app.crud import ObjectSession, user_crud
from app.deps.session import get_object_session
from app.exc.user import UserNotFound
from app.models import User


async def get_user(
    user_id: int = Query(), session: ObjectSession = Depends(get_object_session)
) -> User:
    user = await user_crud.get_one(session, id=user_id)
    if user is not None:
        return user
    raise UserNotFound()
