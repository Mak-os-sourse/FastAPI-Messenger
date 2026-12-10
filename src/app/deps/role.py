from typing import Any

from fastapi import Depends, Path

from app.crud import ObjectSession, role_crud
from app.deps.auth import auth_user
from app.deps.chat import get_chat_user
from app.deps.session import get_object_session
from app.exc.chat import UserBanned, UserNoRights
from app.exc.role import RoleNotFound
from app.models import ChatRelationships, Role, User


async def get_request_role(
    session: ObjectSession,
    relation: ChatRelationships,
    **kwargs: Any,
) -> Role | None:
    if relation.is_banned and not relation.is_owner:
        raise UserBanned()

    if relation.chat.type != "group":
        raise UserNoRights()

    role = await role_crud.get_one(session, id=relation.role_id, chat_id=relation.chat_id, **kwargs)
    if relation.is_owner:
        return role
    if role is None:
        raise UserNoRights()
    return role


async def get_chat_role_manager(
    relation: ChatRelationships = Depends(get_chat_user),
    session: ObjectSession = Depends(get_object_session),
) -> ChatRelationships:
    await get_request_role(session, relation, can_manage_role=True)
    return relation


async def get_managed_role(
    chat_id: int = Path(),
    role_id: int = Path(),
    user: User = Depends(auth_user),
    session: ObjectSession = Depends(get_object_session),
) -> Role:
    role = await role_crud.get_one(
        session,
        id=role_id,
        chat_id=chat_id,
    )
    if role is None:
        raise RoleNotFound()

    relation = await get_chat_user(chat_id=chat_id, user=user, session=session)
    await get_request_role(session, relation, can_manage_role=True)
    return role
