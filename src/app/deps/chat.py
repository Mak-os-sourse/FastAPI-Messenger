from dataclasses import dataclass

from fastapi import Depends, Path

from app.crud import (
    ObjectSession,
    chat_crud,
    chat_direct_crud,
    chat_group_crud,
    chat_relationships_crud,
    role_crud,
)
from app.deps.auth import auth_user
from app.deps.session import get_object_session
from app.exc.chat import ChatNotFound, UserNoRights, UserNotInChat
from app.models import ChatDirect, ChatRelationships, User


@dataclass(slots=True)
class ChatRelationModel:
    chat_id: int
    user_id: int
    relation: ChatRelationships | None


async def get_chat(
    chat_id: int = Path(),
    user: User = Depends(auth_user),
    session: ObjectSession = Depends(get_object_session),
) -> ChatRelationModel:
    chat = await chat_crud.get_one(session, id=chat_id)
    if not chat:
        raise ChatNotFound()

    if chat.type == "direct":
        direct = await chat_direct_crud.get_one(session, id=chat_id)
        if not direct:
            raise ChatNotFound()
        for id in (direct.user_id_one, direct.user_id_two):
            if id == user.id:
                return ChatRelationModel(direct.id, user.id, None)
        raise ChatNotFound()
    if chat.type == "group":
        relation = await chat_relationships_crud.get_one(
            session,
            chat_id=chat_id,
            user_id=user.id,
        )
        if not relation:
            raise ChatNotFound()
        return ChatRelationModel(relation.chat_id, user.id, relation)

    raise ChatNotFound()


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


async def get_chat_members_access(
    chat_id: int = Path(),
    context: ChatRelationModel = Depends(get_chat),
    session: ObjectSession = Depends(get_object_session),
) -> None:
    if context.relation is None:
        raise UserNoRights()

    group = await chat_group_crud.get_one(session, id=chat_id)
    if group is None:
        raise ChatNotFound()

    if group.type == "public":
        return

    relation = context.relation
    if relation.is_owner:
        return

    role = await role_crud.get_one(
        session,
        id=relation.role_id,
        chat_id=chat_id,
    )
    if role is None or not (role.can_accept_join or role.can_kick_members or role.can_ban_members):
        raise UserNoRights()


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
