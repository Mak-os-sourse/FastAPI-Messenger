from sqlalchemy import delete, func, select, update

from app.crud.tools.object import ObjectCrud, ObjectSession
from app.models import ChatRelationships


class ChatRelationshipsCrud(ObjectCrud[ChatRelationships]):
    def __init__(self) -> None:
        super().__init__(ChatRelationships)

    async def role_is_used(self, session: ObjectSession, role_id: int) -> bool:
        stmt = (
            select(func.count())
            .select_from(ChatRelationships)
            .where(ChatRelationships.role_id == role_id)
        )
        return bool(await session.db.scalar(stmt))

    async def set_ban(
        self,
        session: ObjectSession,
        user_id: int,
        chat_id: int,
        is_banned: bool,
    ) -> None:
        stmt = update(ChatRelationships).where(
            ChatRelationships.user_id == user_id,
            ChatRelationships.chat_id == chat_id,
            ChatRelationships.is_owner.is_(False),
        )
        stmt = stmt.values(is_banned=is_banned).returning(ChatRelationships)
        data = await session.db.scalars(stmt)
        await session.db.flush()
        result = data.one_or_none()
        if result is not None and self.cache_crud:
            await self.cache_crud.add(session.redis, result.model_dump())

    async def kick(self, session: ObjectSession, user_id: int, chat_id: int) -> None:
        stmt = delete(ChatRelationships).where(
            ChatRelationships.user_id == user_id,
            ChatRelationships.chat_id == chat_id,
            ChatRelationships.is_owner.is_(False),
        )
        await session.db.execute(stmt)
        await session.db.flush()
        if self.cache_crud:
            await self.cache_crud.delete(session.redis, user_id=user_id, chat_id=chat_id)


chat_relationships_crud = ChatRelationshipsCrud()
