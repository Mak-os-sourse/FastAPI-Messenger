from typing import Any

from fastapi import Depends, Path

from app.crud import ObjectSession, message_crud
from app.deps.chat import ChatRelationModel, get_chat
from app.deps.role import get_request_role
from app.deps.session import get_object_session
from app.exc.message import MessageNotFound
from app.models import Message


async def get_message_context(
    message_id: int = Path(),
    relation: ChatRelationModel = Depends(get_chat),
    session: ObjectSession = Depends(get_object_session),
) -> Message:
    message = await message_crud.get_one(session, id=message_id, chat_id=relation.chat_id)
    if message is None:
        raise MessageNotFound()

    return message


async def ensure_chat_permission(
    session: ObjectSession,
    context: ChatRelationModel,
    **permissions: Any,
) -> None:
    if context.relation is not None:
        await get_request_role(session, context.relation, **permissions)
