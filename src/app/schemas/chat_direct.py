from pydantic import BaseModel


class ChatDirect(BaseModel):
    id: int
    user_id_one: int
    user_id_two: int


class ChatDirectResponse(ChatDirect): ...


class CreateDirectChat(BaseModel):
    companion_id: int
