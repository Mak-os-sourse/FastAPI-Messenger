from fastapi import APIRouter, Body, Depends

from app.crud import ObjectSession, message_crud
from app.deps.chat import get_chat_user
from app.deps.session import get_object_session
from app.exc.user import UserIsNotOwner
from app.models import ChatRelationships
from app.schemas.message import DeleteMessage, NewMessage, UpdateMessage
from app.schemas.success import Success

router = APIRouter(prefix="/messages", tags=["message"])


@router.post("/add")
async def add_message(
    data: NewMessage = Body(),
    session: ObjectSession = Depends(get_object_session),
    chat_relation: ChatRelationships = Depends(get_chat_user),
) -> Success:
    await message_crud.add(
        session, chat_id=chat_relation.chat_id, user_id=chat_relation.user_id, content=data.content
    )
    return Success(success=True)


@router.patch("/update")
async def update_message(
    data: UpdateMessage = Body(),
    session: ObjectSession = Depends(get_object_session),
    chat_relation: ChatRelationships = Depends(get_chat_user),
) -> Success:
    message = await message_crud.get_one(
        session,
        id=data.message_id,
        chat_id=chat_relation.chat_id,
        user_id=chat_relation.user_id,
    )
    if message:
        await message_crud.update(session, id=message.id, content=data.content)
        return Success(success=True)
    raise UserIsNotOwner()


@router.delete("/delete")
async def delete_message(
    data: DeleteMessage = Body(),
    session: ObjectSession = Depends(get_object_session),
    chat_relation: ChatRelationships = Depends(get_chat_user),
) -> Success:
    message = await message_crud.get_one(
        session,
        id=data.message_id,
        chat_id=chat_relation.chat_id,
        user_id=chat_relation.user_id,
    )
    if message:
        await message_crud.delete(session, id=message.id)
        return Success(success=True)
    return UserIsNotOwner()
