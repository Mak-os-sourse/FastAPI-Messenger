from app.models.chat_direct import ChatDirect
from tests.factories.base import BaseFactory
from tests.factories.user import UserFactory


class ChatDirectFactory(BaseFactory):
    class Meta:
        model = ChatDirect

    user_id_one: int
    user_id_two: int

    @classmethod
    async def create(cls, **kwargs):
        if "user_id_one" not in kwargs:
            kwargs["user_id_one"] = (await UserFactory.create()).id
        if "user_id_two" not in kwargs:
            kwargs["user_id_two"] = (await UserFactory.create()).id

        return await super().create(**kwargs)
