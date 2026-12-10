from pathlib import Path as FilePath

from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, Path, UploadFile, status

from app.aws import S3Storage
from app.aws.deps import get_storage
from app.core.settings import settings
from app.crud import ObjectSession, media_relation_crud, message_crud, reaction_crud
from app.deps.chat import ChatRelationModel, get_chat
from app.deps.info_view import ChatInfoView
from app.deps.message import (
    ensure_chat_permission,
    get_message_context,
)
from app.deps.session import get_object_session
from app.exc.chat import UserNoRights
from app.exc.message import ReactionAlreadyExists, ReactionNotFound
from app.models import Message
from app.schemas.message import (
    MediaRelationResponse,
    MessageQuery,
    MessageResponse,
    MessageSearchQuery,
    NewMessage,
    ReactionCreate,
    ReactionResponse,
    UpdateMessage,
)
from app.schemas.notification import NotificationAction
from app.schemas.success import Success
from app.services.notification_messages import notification_messages

router = APIRouter(prefix="/chat/{chat_id}/messages", tags=["Messages"])


def media_key_from_url(url: str) -> str | None:
    prefix = f"{settings.s3.url.rstrip('/')}/{settings.s3.message_media}/"
    if not url.startswith(prefix):
        return None
    return url[len(prefix) :]


info_view = ChatInfoView(
    prefix="",
    object_crud=message_crud,
    get_query_model=MessageQuery,
    search_query_model=MessageSearchQuery,
    response_model=MessageResponse,
    dependencies=[Depends(get_chat)],
)
router.include_router(info_view.create())


@router.post("/send", response_model=MessageResponse)
async def send_message(
    data: NewMessage = Body(),
    relation: ChatRelationModel = Depends(get_chat),
    session: ObjectSession = Depends(get_object_session),
) -> MessageResponse:
    await ensure_chat_permission(session, relation, can_send_message=True)
    message = await message_crud.add(
        session,
        chat_id=relation.chat_id,
        user_id=relation.user_id,
        content=data.content,
    )
    response = MessageResponse(**message.model_dump())
    await notification_messages.send_message(
        session.redis,
        relation.chat_id,
        action=NotificationAction.NEW_MESSAGE,
        data=response.model_dump(),
    )
    return response


@router.post("/send-media", response_model=MessageResponse)
async def send_media(
    content: str = Form(),
    files: list[UploadFile] = File(),
    relation: ChatRelationModel = Depends(get_chat),
    session: ObjectSession = Depends(get_object_session),
    storage: S3Storage = Depends(get_storage),
) -> MessageResponse:
    if len(files) > settings.message.max_files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Too many files",
        )
    await ensure_chat_permission(session, relation, can_send_media=True)
    message = await message_crud.add(
        session,
        chat_id=relation.chat_id,
        user_id=relation.user_id,
        content=content,
    )
    media_relations: list[MediaRelationResponse] = []
    for index, file in enumerate(files, start=1):
        suffix = FilePath(file.filename or "file.bin").suffix
        key = f"message-{message.id}-{index}{suffix}"
        await storage.upload(
            bucket=settings.s3.message_media,
            key=key,
            file=await file.read(),
        )
        media_relation = await media_relation_crud.add(
            session,
            message_id=message.id,
            url=f"{settings.s3.url.rstrip('/')}/{settings.s3.message_media}/{key}",
        )
        media_relations.append(MediaRelationResponse(**media_relation.model_dump()))

    data = message.model_dump()
    data["media_relation"] = media_relations
    response = MessageResponse(**data)
    await notification_messages.send_message(
        session.redis,
        relation.chat_id,
        action=NotificationAction.NEW_MESSAGE,
        data=response.model_dump(),
    )
    return response


@router.patch("/{message_id}/update", response_model=MessageResponse)
async def update_message(
    data: UpdateMessage = Body(),
    relation: ChatRelationModel = Depends(get_chat),
    message: Message = Depends(get_message_context),
    session: ObjectSession = Depends(get_object_session),
) -> MessageResponse:
    await ensure_chat_permission(session, relation, can_manage_message=True)
    if relation.relation is None and message.user_id != relation.user_id:
        raise UserNoRights()

    message = await message_crud.update(
        session,
        id=message.id,
        content=data.content,
    )
    response = MessageResponse(**message.model_dump())
    await notification_messages.send_message(
        session.redis,
        relation.chat_id,
        action=NotificationAction.UPDATE_MESSAGE,
        data=response.model_dump(),
    )
    return response


@router.delete("/{message_id}/delete", response_model=Success)
async def delete_message(
    relation: ChatRelationModel = Depends(get_chat),
    message: Message = Depends(get_message_context),
    session: ObjectSession = Depends(get_object_session),
    storage: S3Storage = Depends(get_storage),
) -> Success:
    await ensure_chat_permission(session, relation, can_manage_message=True)
    if relation.relation is None and message.user_id != relation.user_id:
        raise UserNoRights()

    media_relations = await media_relation_crud.get_all(
        session,
        {"message_id": message.id},
        limit=settings.message.max_files,
    )
    for media_relation in media_relations:
        key = media_key_from_url(media_relation.url)
        if key is not None:
            await storage.delete(
                bucket=settings.s3.message_media,
                key=key,
            )

    await message_crud.delete(session, id=message.id)
    await notification_messages.send_message(
        session.redis,
        relation.chat_id,
        action=NotificationAction.DELETE_MESSAGE,
        data={"id": message.id, "chat_id": relation.chat_id},
    )
    return Success(success=True)


@router.post("/{message_id}/reactions/add", response_model=ReactionResponse)
async def add_reaction(
    data: ReactionCreate = Body(),
    relation: ChatRelationModel = Depends(get_chat),
    message: Message = Depends(get_message_context),
    session: ObjectSession = Depends(get_object_session),
) -> ReactionResponse:
    await ensure_chat_permission(session, relation, can_send_react=True)

    reaction = await reaction_crud.add_on_conflict_do_nothing(
        session,
        "unique_message_reaction",
        message_id=message.id,
        user_id=relation.user_id,
        reaction=data.reaction,
    )
    if reaction is None:
        raise ReactionAlreadyExists()
    response = ReactionResponse(**reaction.model_dump())
    await notification_messages.send_message(
        session.redis,
        relation.chat_id,
        action=NotificationAction.NEW_REACTION,
        data={**response.model_dump(), "chat_id": relation.chat_id},
    )
    return response


@router.delete("/{message_id}/reactions/{reaction_id}/delete", response_model=Success)
async def delete_reaction(
    reaction_id: int = Path(),
    relation: ChatRelationModel = Depends(get_chat),
    message: Message = Depends(get_message_context),
    session: ObjectSession = Depends(get_object_session),
) -> Success:
    reaction = await reaction_crud.get_one(
        session,
        id=reaction_id,
        message_id=message.id,
    )
    if reaction is None:
        raise ReactionNotFound()

    if relation.relation is None:
        if reaction.user_id != relation.user_id:
            raise UserNoRights()
    else:
        await ensure_chat_permission(session, relation, can_manage_message=True)

    await reaction_crud.delete(session, id=reaction.id)
    await notification_messages.send_message(
        session.redis,
        relation.chat_id,
        action=NotificationAction.DELETE_REACTION,
        data={
            "id": reaction.id,
            "message_id": message.id,
            "chat_id": relation.chat_id,
        },
    )
    return Success(success=True)
