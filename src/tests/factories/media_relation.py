from app.models import MediaRelation
from tests.factories.base import BaseFactory
from tests.factories.message import MessageFactory


class MediaRelationFactory(BaseFactory[MediaRelation]):
    class Meta:
        model = MediaRelation

    message_id: int
    url: str = "http://example.com/media.jpg"

    @classmethod
    async def create(cls, **kwargs):
        if "message_id" not in kwargs:
            kwargs["message_id"] = (await MessageFactory.create()).id
        return await super().create(**kwargs)
