from sqlalchemy import update

from app.crud.tools.object import ObjectCrud, ObjectSession
from app.models import Role


class RoleCrud(ObjectCrud[Role]):
    def __init__(self) -> None:
        super().__init__(Role)

    async def clear_default(
        self,
        session: ObjectSession,
        chat_id: int,
        exclude_id: int | None = None,
    ) -> None:
        stmt = update(Role).where(
            Role.chat_id == chat_id,
            Role.is_default.is_(True),
        )
        if exclude_id is not None:
            stmt = stmt.where(Role.id != exclude_id)
        stmt = stmt.values(is_default=False)

        await session.db.execute(stmt)
        await session.db.flush()
        if self.cache_crud:
            await self.cache_crud.delete(session.redis, chat_id=chat_id)


role_crud = RoleCrud()
