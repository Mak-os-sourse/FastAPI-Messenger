from typing import Literal

from app.crud.tools.object import ObjectCrud, ObjectSession
from app.models import Chat


class ChatCrud(ObjectCrud[Chat]):
    def __init__(self) -> None:
        super().__init__(Chat)

    async def add(self, session: ObjectSession, type: Literal["group", "direct"]) -> Chat:
        return await super().add(session, type=type)


chat_crud = ChatCrud()
