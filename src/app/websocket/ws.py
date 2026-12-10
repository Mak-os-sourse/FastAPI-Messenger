from functools import partial

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
    WebSocketException,
    status,
)
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache
from app.core.db import db
from app.crud import ObjectSession, chat_direct_crud, chat_relationships_crud
from app.deps.auth import ws_auth_user
from app.deps.chat import get_chat
from app.models import User
from app.schemas.notification import WebSocketNotificationResponse
from app.schemas.room import RoomSignal
from app.services.notification_messages import notification_chat_registry, notification_messages
from app.websocket.manager import manager, root_manager

router = APIRouter()


@router.websocket("/ws/{user_id}")
async def ws_endpoint(
    ws: WebSocket,
    user_id: int,
    user: User = Depends(ws_auth_user),
    redis: Redis = Depends(cache.get_redis),
    session: AsyncSession = Depends(db.get_session),
) -> None:
    if user_id != user.id:
        raise WebSocketException(status.WS_1008_POLICY_VIOLATION)

    await manager.connect(user_id, ws)
    try:
        object_session = ObjectSession(session, redis)

        relations = await chat_relationships_crud.get_all(
            object_session,
            {"user_id": user.id},
            limit=None,
        )
        direct_chats = await chat_direct_crud.get_for_user(object_session, user.id)
        chat_ids = [relation.chat_id for relation in relations]
        chat_ids.extend(chat.id for chat in direct_chats)

        async for notification in notification_messages.listen(
            redis,
            chat_ids=chat_ids,
            get_chat_ids=partial(notification_chat_registry.get_chat_ids, user.id),
        ):
            if notification is None:
                continue

            response = WebSocketNotificationResponse(
                action=notification.action,
                data=notification.data,
            )
            await manager.send_message(user_id, response.model_dump_json())
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(user_id, ws)


@router.websocket("/room/{chat_id}")
async def room_endpoint(
    ws: WebSocket,
    chat_id: int,
    user: User = Depends(ws_auth_user),
    redis: Redis = Depends(cache.get_redis),
    session: AsyncSession = Depends(db.get_session),
) -> None:
    object_session = ObjectSession(session, redis)
    try:
        await get_chat(chat_id=chat_id, user=user, session=object_session)
    except HTTPException as error:
        raise WebSocketException(status.WS_1008_POLICY_VIOLATION, str(error.detail)) from error

    await root_manager.connect(chat_id, user.id, ws)
    try:
        while True:
            try:
                signal = RoomSignal.model_validate_json(await ws.receive_text())
            except ValueError as error:
                raise WebSocketException(
                    status.WS_1008_POLICY_VIOLATION,
                    "Invalid message",
                ) from error
            await root_manager.send(chat_id, user.id, signal.model_dump())
    except WebSocketDisconnect:
        pass
    finally:
        root_manager.disconnect(chat_id, user.id, ws)
        await root_manager.send(
            chat_id,
            user.id,
            RoomSignal(action="UserLeft", data={"user_id": user.id}).model_dump(),
        )
