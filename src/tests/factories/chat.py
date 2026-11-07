from app.models import Chat
from tests.factories.base import BaseFactory


class ChatFactory(BaseFactory[Chat]):
    class Meta:
        model = Chat

    type = "direct"
