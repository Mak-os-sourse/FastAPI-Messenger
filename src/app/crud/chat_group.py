from typing import Literal

from app.crud.chat import chat_crud
from app.crud.tools.object import ObjectCrud, ObjectSession
from app.models import ChatGroup


class ChatGroupCrud(ObjectCrud[ChatGroup]):
    def __init__(self) -> None:
        super().__init__(ChatGroup)

    async def add(
        self,
        session: ObjectSession,
        type: Literal["public", "private"],
        name: str | None = None,
        description: str | None = None,
        admin_only: bool = False,
        image: str | None = None,
    ) -> ChatGroup:
        chat = await chat_crud.add(session, type="group")
        return await super().add(
            session,
            id=chat.id,
            type=type,
            name=name,
            description=description,
            admin_only=admin_only,
            image=image,
        )

    async def delete(self, session, id: int):
        await chat_crud.delete(session, id=id)


chat_group_crud = ChatGroupCrud()
