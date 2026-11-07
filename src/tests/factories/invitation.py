from factory import LazyAttribute, SubFactory

from app.models import Invitation
from tests.factories.base import BaseFactory
from tests.factories.chat import ChatFactory
from tests.factories.user import UserFactory


class InvitationFactory(BaseFactory[Invitation]):
    class Meta:
        model = Invitation

    user = SubFactory(UserFactory)

    user_id = LazyAttribute(lambda m: m.user.id)
    chat_id: int

    @classmethod
    async def create(cls, **kwargs):
        if "chat_id" not in kwargs:
            kwargs["chat_id"] = (await ChatFactory.create(type="group")).id
        return await super().create(**kwargs)
