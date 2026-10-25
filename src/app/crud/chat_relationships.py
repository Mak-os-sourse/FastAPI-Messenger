from sqlalchemy import delete, update

from app.crud.tools.object import ObjectCrud, ObjectSession
from app.models.chat_relationships import ChatRelationships


class ChatRelationshipsCrud(ObjectCrud[ChatRelationships]):
    def __init__(self) -> None:
        super().__init__(ChatRelationships)

    async def add(
        self,
        session: ObjectSession,
        chat_id: int,
        user_id: int,
        is_admin: bool = False,
    ) -> ChatRelationships:
        return await super().add(
            session=session,
            chat_id=chat_id,
            user_id=user_id,
            is_admin=is_admin,
        )

    async def extended_rights(self, session: ObjectSession, user_id: int, chat_id: int) -> None:
        stmt = (
            update(ChatRelationships)
            .where(ChatRelationships.user_id == user_id, ChatRelationships.chat_id == chat_id)
            .values(is_admin=True)
            .returning(ChatRelationships)
        )
        data = await session.db.scalars(stmt)
        await session.db.flush()
        await self.cache_crud.add(session.redis, data.one().model_dump())

    async def leave(self, session: ObjectSession, user_id: int, chat_id: int) -> None:
        stmt = delete(ChatRelationships).where(
            ChatRelationships.user_id == user_id,
            ChatRelationships.chat_id == chat_id,
        )
        await session.db.execute(stmt)
        await session.db.flush()
        await self.cache_crud.delete(session.redis, user_id=user_id, cache_id=chat_id)


chat_relationships_crud = ChatRelationshipsCrud()
