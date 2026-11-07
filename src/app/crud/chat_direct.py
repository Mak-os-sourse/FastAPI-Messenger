from app.crud.chat import chat_crud
from app.crud.tools.object import ObjectCrud, ObjectSession
from app.models import ChatDirect


class ChatDirectCrud(ObjectCrud[ChatDirect]):
    def __init__(self) -> None:
        super().__init__(ChatDirect)

    async def add(
        self,
        session: ObjectSession,
        user_id_one: int,
        user_id_two: int,
    ) -> ChatDirect | None:
        user_ids = (user_id_one, user_id_two)
        chat = await chat_crud.add(session, type="direct")
        return await super().add(
            session, id=chat.id, user_id_one=min(user_ids), user_id_two=max(user_ids)
        )

    async def add_on_conflict_do_nothing(
        self, session, constraint, user_id_one: int, user_id_two: int
    ):
        user_ids = (user_id_one, user_id_two)
        chat = await chat_crud.add(session, type="direct")
        return await super().add_on_conflict_do_nothing(
            session, constraint, id=chat.id, user_id_one=min(user_ids), user_id_two=max(user_ids)
        )

    async def delete(self, session: ObjectSession, id: int) -> None:
        await chat_crud.delete(session, id=id)


chat_direct_crud = ChatDirectCrud()
