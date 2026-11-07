from pathlib import Path

from fastapi import APIRouter, Body, Depends, UploadFile

from app.core.settings import settings
from app.crud import ObjectSession, chat_group_crud, chat_relationships_crud
from app.deps.auth import auth_user
from app.deps.chat import get_chat_owner, get_chat_user
from app.deps.file import get_image
from app.deps.role import get_request_role
from app.deps.session import get_object_session
from app.models import ChatRelationships, User
from app.schemas.chat_group import (
    ChatGroupResponse,
    CreateGroupChat,
    UpdateChat,
)
from app.schemas.success import Success
from app.services.avatar_manager import avatar_manager

router = APIRouter(prefix="/chat/group", tags=["Chat-group"])


@router.post("/create", response_model=ChatGroupResponse)
async def create_chat(
    user: User = Depends(auth_user),
    create_chat: CreateGroupChat = Body(),
    session: ObjectSession = Depends(get_object_session),
) -> ChatGroupResponse:
    chat = await chat_group_crud.add(session, **create_chat.model_dump())
    await chat_relationships_crud.add(session, chat_id=chat.id, user_id=user.id, is_owner=True)
    return ChatGroupResponse(**chat.model_dump())


@router.patch("/{chat_id}/update", response_model=ChatGroupResponse)
async def update_chat(
    relation: ChatRelationships = Depends(get_chat_user),
    update_chat: UpdateChat = Body(),
    session: ObjectSession = Depends(get_object_session),
) -> ChatGroupResponse:
    await get_request_role(session, relation, can_change_group=True)

    data = update_chat.model_dump(exclude_none=True)
    result = await chat_group_crud.update(session, id=relation.chat_id, **data)
    return ChatGroupResponse(**result.model_dump())


@router.delete("/{chat_id}/delete", response_model=Success)
async def delete_chat(
    relation: ChatRelationships = Depends(get_chat_owner),
    session: ObjectSession = Depends(get_object_session),
) -> Success:
    await chat_group_crud.delete(session, id=relation.chat_id)
    return Success(success=True)


@router.put("/{chat_id}/avatar/update", response_model=Success)
async def update_avatar(
    relation: ChatRelationships = Depends(get_chat_user),
    image: UploadFile = Depends(get_image),
    session: ObjectSession = Depends(get_object_session),
) -> Success:
    await get_request_role(session, relation, can_change_group=True)

    suffix = Path(image.filename or "base.png").suffix
    await avatar_manager.save(
        id=relation.chat_id,
        bucket=settings.s3.chat_bucket,
        file=(await image.read()),
        input_format=suffix,
    )
    await chat_group_crud.update(
        session,
        relation.chat_id,
        image=avatar_manager.get_url_file(id=relation.chat_id, bucket=settings.s3.chat_bucket),
    )
    return Success(success=True)
