from typing import Any

from app.crud.tools.cache import CacheCrud
from app.crud.tools.object import ObjectCrud, ObjectSession
from app.models import User
from app.schemas.user import User as UserDTO


class UserCrud(ObjectCrud[User]):
    def __init__(self) -> None:
        super().__init__(User, cache_crud=CacheCrud("user", UserDTO.model_fields.keys()))

    async def add(
        self,
        session: ObjectSession,
        username: str,
        name: str,
        password: str,
        email: str,
        **kargs: Any,
    ) -> User:
        return await super().add(
            session, username=username, name=name, password=password, email=email, **kargs
        )


user_crud = UserCrud()
