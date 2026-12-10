from app.models import Reaction
from tests.factories.base import BaseFactory
from tests.factories.message import MessageFactory
from tests.factories.user import UserFactory


class ReactionFactory(BaseFactory[Reaction]):
    class Meta:
        model = Reaction

    message_id: int
    user_id: int
    reaction: str = "👍"

    @classmethod
    async def create(cls, **kwargs):
        if "message_id" not in kwargs:
            kwargs["message_id"] = (await MessageFactory.create()).id
        if "user_id" not in kwargs:
            kwargs["user_id"] = (await UserFactory.create()).id
        return await super().create(**kwargs)
