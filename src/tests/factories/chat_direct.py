from app.models import ChatDirect
from tests.factories.base import BaseFactory
from tests.factories.chat import ChatFactory
from tests.factories.user import UserFactory


class ChatDirectFactory(BaseFactory[ChatDirect]):
    class Meta:
        model = ChatDirect

    id: int
    user_id_one: int
    user_id_two: int

    @classmethod
    async def create(cls, **kwargs):
        if "user_id_one" not in kwargs:
            kwargs["user_id_one"] = (await UserFactory.create()).id
        if "user_id_two" not in kwargs:
            kwargs["user_id_two"] = (await UserFactory.create()).id
        if "id" not in kwargs:
            kwargs["id"] = (await ChatFactory.create()).id
        return await super().create(**kwargs)
