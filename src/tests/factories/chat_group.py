from factory.faker import Faker

from app.models import ChatGroup
from tests.factories.base import BaseFactory
from tests.factories.chat import ChatFactory


class ChatGroupFactory(BaseFactory[ChatGroup]):
    class Meta:
        model = ChatGroup

    type: str = "public"
    name: str = Faker("name")
    description = Faker("text", max_nb_chars=50)
    admin_only: bool = False
    id: int

    @classmethod
    async def create(cls, **kwargs):
        if "id" not in kwargs:
            kwargs["id"] = (await ChatFactory.create(type="group")).id
        return await super().create(**kwargs)
