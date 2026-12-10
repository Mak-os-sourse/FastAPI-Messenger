from fastapi import APIRouter, Body, Depends

from app.crud import ObjectSession, chat_direct_crud, user_crud
from app.deps.auth import auth_user
from app.deps.chat import get_chat_direct
from app.deps.info_view import DirectChatInfoView
from app.deps.session import get_object_session
from app.exc.chat import ChatAlreadyCreated
from app.exc.user import UserNotFound
from app.models import ChatDirect, User
from app.schemas.chat_direct import (
    ChatDirectQuery,
    ChatDirectResponse,
    ChatDirectSearchQuery,
    CreateDirectChat,
)
from app.schemas.success import Success
from app.services.notification_messages import notification_chat_registry

router = APIRouter(prefix="/chat/direct", tags=["Chat-direct"])

info_view = DirectChatInfoView(
    prefix="",
    object_crud=chat_direct_crud,
    get_query_model=ChatDirectQuery,
    search_query_model=ChatDirectSearchQuery,
    response_model=ChatDirectResponse,
)
router.include_router(info_view.create())


@router.post("/create", response_model=ChatDirectResponse)
async def create_chat(
    user: User = Depends(auth_user),
    create_chat_model: CreateDirectChat = Body(),
    object_session: ObjectSession = Depends(get_object_session),
) -> ChatDirectResponse:
    if user.id == create_chat_model.companion_id:
        raise ChatAlreadyCreated()

    companion = await user_crud.get_one(object_session, id=create_chat_model.companion_id)
    if companion is None:
        raise UserNotFound()

    chat = await chat_direct_crud.add_on_conflict_do_nothing(
        object_session,
        "unique_chat_direct",
        user_id_one=user.id,
        user_id_two=create_chat_model.companion_id,
    )
    if chat is None:
        raise ChatAlreadyCreated()

    notification_chat_registry.add(user.id, chat.id)
    notification_chat_registry.add(companion.id, chat.id)

    return ChatDirectResponse(**chat.model_dump())


@router.delete("/{chat_id}/delete", response_model=Success)
async def delete_chat(
    chat: ChatDirect = Depends(get_chat_direct),
    object_session: ObjectSession = Depends(get_object_session),
) -> Success:
    await chat_direct_crud.delete(object_session, id=chat.id)
    return Success(success=True)
