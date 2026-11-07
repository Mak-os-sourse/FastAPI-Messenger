from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache
from app.core.db import db
from app.crud import message_crud
from app.deps.auth import ws_auth_user
from app.models import User
from app.schemas.message import MessageResponse, NewMessage, NewMessageRequest
from app.websocket.tools import WSDpends, WSRouter

router = WSRouter()


# Don`t work
@router.router("NewMessage", request_model=NewMessageRequest)
async def new_message(
    data: NewMessage,
    user: User = WSDpends(ws_auth_user),
    redis: Redis = WSDpends(cache.get_redis),
    session: AsyncSession = WSDpends(db.get_session),
) -> MessageResponse:
    message = await message_crud.add(
        session=session,  # type: ignore[arg-type]
        chat_id=data.chat_id,
        user_id=user.id,
        content=data.content,
    )
    # await notification_messages.send_message(redis, data.chat_id)
    return MessageResponse(**message.model_dump())
