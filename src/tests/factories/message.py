from app.models import Message
from tests.factories.base import BaseFactory
from tests.factories.chat import ChatFactory
from tests.factories.user import UserFactory


class MessageFactory(BaseFactory[Message]):
    class Meta:
        model = Message

    chat_id: int
    user_id: int
    content: str = "message"

    @classmethod
    async def create(cls, **kwargs):
        if "chat_id" not in kwargs:
            kwargs["chat_id"] = (await ChatFactory.create(type="group")).id
        if "user_id" not in kwargs:
            kwargs["user_id"] = (await UserFactory.create()).id
        return await super().create(**kwargs)
