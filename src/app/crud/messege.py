from app.crud.tools.object import ObjectCrud, ObjectSession
from app.models.messege import Messege


class MessegeCrud(ObjectCrud[Messege]):
    def __init__(self) -> None:
        super().__init__(Messege)

    async def add(
        self,
        session: ObjectSession,
        chat_id: int,
        user_id: int,
        content: str,
    ) -> Messege:
        return await super().add(
            session=session,
            chat_id=chat_id,
            user_id=user_id,
            content=content,
        )


messege_crud = MessegeCrud()
