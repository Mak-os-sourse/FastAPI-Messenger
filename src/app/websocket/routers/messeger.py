from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache
from app.core.db import db
from app.crud.messege import messege_crud
from app.deps.auth import ws_auth_user
from app.models.user import User
from app.schemas.messege import MessegeResponse, NewMessege, NewMessegeRequest
from app.websocket.tools import WSDpends, WSRouter

router = WSRouter()


# Don`t work
@router.router("NewMessege", request_model=NewMessegeRequest)
async def new_messege(
    data: NewMessege,
    user: User = WSDpends(ws_auth_user),
    redis: Redis = WSDpends(cache.get_redis),
    session: AsyncSession = WSDpends(db.get_session),
) -> MessegeResponse:
    messege = await messege_crud.add(
        session=session,  # type: ignore[arg-type]
        chat_id=data.chat_id,
        user_id=user.id,
        content=data.content,
    )
    # await notification_messeges.send_messege(redis, data.chat_id)
    return MessegeResponse(**messege.model_dump())
