from collections.abc import Sequence

from sqlalchemy import or_

from app.crud.chat import chat_crud
from app.crud.tools.object import ObjectCrud, ObjectSession
from app.models import ChatDirect


class ChatDirectCrud(ObjectCrud[ChatDirect]):
    def __init__(self) -> None:
        super().__init__(ChatDirect)

    async def get_for_user(
        self,
        session: ObjectSession,
        user_id: int,
    ) -> Sequence[ChatDirect]:
        return await self.db_crud.get_all(
            session.db,
            {},
            limit=None,
            whereclause=[
                or_(
                    ChatDirect.user_id_one == user_id,
                    ChatDirect.user_id_two == user_id,
                )
            ],
        )

    async def add(
        self,
        session: ObjectSession,
        user_id_one: int,
        user_id_two: int,
    ) -> ChatDirect:
        user_ids = (user_id_one, user_id_two)
        chat = await chat_crud.add(session, type="direct")
        return await super().add(
            session, id=chat.id, user_id_one=min(user_ids), user_id_two=max(user_ids)
        )

    async def add_on_conflict_do_nothing(
        self,
        session: ObjectSession,
        constraint: str,
        user_id_one: int,
        user_id_two: int,
    ) -> ChatDirect | None:
        user_ids = (user_id_one, user_id_two)
        chat = await chat_crud.add(session, type="direct")
        result = await super().add_on_conflict_do_nothing(
            session,
            constraint,
            id=chat.id,
            user_id_one=min(user_ids),
            user_id_two=max(user_ids),
        )
        if result is None:
            await chat_crud.delete(session, id=chat.id)
        return result

    async def delete(self, session: ObjectSession, id: int) -> None:
        await chat_crud.delete(session, id=id)


chat_direct_crud = ChatDirectCrud()
