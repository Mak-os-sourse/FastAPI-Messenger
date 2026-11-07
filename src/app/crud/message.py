from app.crud.tools.object import ObjectCrud
from app.models import Message

message_crud = ObjectCrud[Message](Message)
