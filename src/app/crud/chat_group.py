from typing import Literal

from app.crud.tools.object import ObjectCrud, ObjectSession
from app.models.chat_group import ChatGroup


class ChatCrud(ObjectCrud[ChatGroup]):
    def __init__(self) -> None:
        super().__init__(ChatGroup)

    async def add(
        self,
        session: ObjectSession,
        type: Literal["direct", "group"],
        name: str | None = None,
        description: str | None = None,
        admin_only: bool = False,
        image: str | None = None,
    ) -> ChatGroup:
        return await super().add(
            session,
            type=type,
            name=name,
            description=description,
            admin_only=admin_only,
            image=image,
        )


chat_group_crud = ChatCrud()
