from pydantic import BaseModel

from app.websocket.tools.schemas import WebSocketRequest


class Message(BaseModel):
    chat_id: int
    user_id: int
    content: str
    create_at: int


class MessageResponse(Message): ...


class NewMessageRequest(WebSocketRequest):
    token: str
    chat_id: int
    content: str


class NewMessage(BaseModel):
    content: str


class DeleteMessage(BaseModel):
    message_id: int


class UpdateMessage(BaseModel):
    message_id: int
    content: str
