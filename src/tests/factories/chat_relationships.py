from factory.declarations import LazyAttribute, SubFactory

from app.models import ChatRelationships
from tests.factories.base import BaseFactory
from tests.factories.chat import ChatFactory
from tests.factories.role import RoleFactory
from tests.factories.user import UserFactory


class ChatRelationshipsFactory(BaseFactory[ChatRelationships]):
    class Meta:
        model = ChatRelationships

    user = SubFactory(UserFactory)

    user_id: int = LazyAttribute(lambda m: m.user.id)
    chat_id: int
    role_id: int
    is_owner: bool = False
    is_banned: bool = False

    @classmethod
    async def create(cls, **kwargs):
        if "chat_id" not in kwargs:
            kwargs["chat_id"] = (await ChatFactory.create(type="group")).id
        if "role_id" not in kwargs:
            kwargs["role_id"] = (await RoleFactory.create(chat_id=kwargs["chat_id"])).id
        return await super().create(**kwargs)
