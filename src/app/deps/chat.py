from fastapi import Depends, Path

from app.crud import ObjectSession, chat_direct_crud, chat_relationships_crud
from app.deps.auth import auth_user
from app.deps.session import get_object_session
from app.exc.chat import ChatNotFound, UserNotInChat
from app.models import ChatDirect, ChatRelationships, User


async def get_chat_user(
    chat_id: int = Path(),
    user: User = Depends(auth_user),
    session: ObjectSession = Depends(get_object_session),
) -> ChatRelationships:
    chat = await chat_relationships_crud.get_one(
        session,
        chat_id=chat_id,
        user_id=user.id,
    )

    if chat is None:
        raise UserNotInChat()

    return chat


async def get_chat_owner(
    chat_id: int = Path(),
    user: User = Depends(auth_user),
    session: ObjectSession = Depends(get_object_session),
) -> ChatRelationships:
    chat = await chat_relationships_crud.get_one(
        session,
        chat_id=chat_id,
        user_id=user.id,
        is_owner=True,
    )

    if chat is None:
        raise UserNotInChat()

    return chat


async def get_chat_direct(
    chat_id: int = Path(),
    user: User = Depends(auth_user),
    session: ObjectSession = Depends(get_object_session),
) -> ChatDirect:
    chat = await chat_direct_crud.get_one(session, id=chat_id)
    if chat is None:
        raise ChatNotFound()

    if user.id not in (chat.user_id_one, chat.user_id_two):
        raise UserNotInChat()

    return chat
